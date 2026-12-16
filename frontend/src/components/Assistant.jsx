import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { ArrowUp, Bot, Cpu, ExternalLink, Mic, RotateCcw, Sparkles, X } from "lucide-react";
import { api } from "../lib/api";
import { useApp } from "../lib/store";
import { hostOf } from "../lib/format";
import { StatusChip } from "./ui";

const SpeechRecognition = typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);
const STARTERS = [
  "Ask me questions to complete my profile",
  "What have I applied to?",
  "What's scheduled next?",
  "How do split train tickets work?",
];

function Action({ action, onApply, onOpen }) {
  if (action.type === "application") {
    return (
      <button className="candidate" style={{ padding: "10px 12px" }} onClick={() => onOpen(action.id)}>
        <span style={{ flex: 1, minWidth: 0 }} className="small"><b>{action.title}</b></span>
        <StatusChip status={action.status} />
      </button>
    );
  }
  if (action.type === "candidate") {
    return (
      <button className="candidate" style={{ padding: "10px 12px" }} onClick={() => onApply(action.url)}>
        <span className="favicon" style={{ width: 28, height: 28 }}>
          <img src={`https://www.google.com/s2/favicons?domain=${hostOf(action.url)}&sz=64`} alt="" />
        </span>
        <span style={{ flex: 1, minWidth: 0 }} className="small">
          <b style={{ display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{action.title}</b>
          <span className="tiny muted">{hostOf(action.url)}</span>
        </span>
        <span className="btn btn-soft btn-sm">Apply</span>
      </button>
    );
  }
  if (action.type === "note") return <span className="chip green">✓ {action.text}</span>;
  if (action.type === "hint") return <span className="tiny muted">{action.text}</span>;
  return null;
}

export default function Assistant() {
  const { toast } = useApp();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [llm, setLlm] = useState(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const listRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    api("/assistant/").then((r) => { setMessages(r.messages); setLlm(r.llm); }).catch(() => {});
    setTimeout(() => inputRef.current?.focus(), 200);
  }, [open]);

  useEffect(() => {
    const onKey = (e) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "j") { e.preventDefault(); setOpen((o) => !o); } };
    const onOpen = () => setOpen(true);
    window.addEventListener("keydown", onKey);
    window.addEventListener("apply4me:assistant", onOpen);
    return () => { window.removeEventListener("keydown", onKey); window.removeEventListener("apply4me:assistant", onOpen); };
  }, []);

  useEffect(() => { listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" }); }, [messages, busy]);

  async function send(value = text) {
    const message = value.trim();
    if (!message || busy) return;
    setText("");
    setMessages((m) => [...m, { role: "user", content: message, at: new Date().toISOString() }]);
    setBusy(true);
    try {
      const res = await api("/assistant/chat/", { method: "POST", body: { message } });
      setMessages((m) => [...m, ...res.messages]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: e.message, at: new Date().toISOString() }]);
    } finally { setBusy(false); }
  }

  async function applyTo(url) {
    setBusy(true);
    try {
      const res = await api("/applications/analyze/", { method: "POST", body: { url, command: "from assistant" } });
      setOpen(false);
      navigate(`/applications/${res.application.id}`);
    } catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  }

  async function reset() {
    await api("/assistant/reset/", { method: "POST" });
    setMessages([]);
  }

  function voice() {
    if (!SpeechRecognition) return toast("Voice input needs Chrome, Edge or Safari.", "error");
    const rec = new SpeechRecognition();
    rec.lang = navigator.language || "en-US";
    rec.interimResults = true;
    let finalText = "";
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) finalText += e.results[i][0].transcript; else interim += e.results[i][0].transcript;
      }
      setText((finalText + interim).trim());
    };
    rec.onend = () => { setListening(false); if (finalText.trim()) send(finalText.trim()); };
    setListening(true);
    rec.start();
  }

  return (
    <>
      <button className={`assistant-fab ${open ? "hidden" : ""}`} onClick={() => setOpen(true)} aria-label="Open assistant" title="Assistant (Ctrl/⌘ J)">
        <Sparkles size={22} />
      </button>
      <aside className={`assistant-panel ${open ? "open" : ""}`} aria-hidden={!open}>
        <header className="assistant-head">
          <div className="assistant-avatar"><Bot size={18} /></div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div className="h3">Assistant</div>
            <div className="tiny muted row" style={{ gap: 5 }}>
              <Cpu size={11} />
              {llm ? (llm.available ? `${llm.model} · open-source · runs locally` : "Model offline · basics still work") : "…"}
            </div>
          </div>
          <button className="btn btn-ghost btn-icon btn-sm" onClick={reset} title="New conversation"><RotateCcw size={15} /></button>
          <button className="btn btn-ghost btn-icon btn-sm" onClick={() => setOpen(false)} title="Close"><X size={16} /></button>
        </header>

        <div className="assistant-list" ref={listRef}>
          {messages.length === 0 && (
            <div className="assistant-empty">
              <div className="h2" style={{ fontSize: 26 }}>Hi! How can I help?</div>
              <p className="small soft">Ask me anything about your applications, or let me ask <i>you</i> a few questions to finish your profile.
                Paste an event link and I'll apply.</p>
              <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 8 }}>
                {STARTERS.map((s) => <button key={s} className="suggestion" style={{ justifyContent: "flex-start" }} onClick={() => send(s)}>{s}</button>)}
              </div>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`bubble-row ${m.role}`}>
              <div className={`bubble ${m.role}`}>
                {m.content}
                {m.actions?.length > 0 && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 10 }}>
                    {m.actions.map((a, j) => <Action key={j} action={a} onApply={applyTo}
                      onOpen={(id) => { setOpen(false); navigate(`/applications/${id}`); }} />)}
                  </div>
                )}
              </div>
            </div>
          ))}
          {busy && <div className="bubble-row assistant"><div className="bubble assistant typing"><span /><span /><span /></div></div>}
        </div>

        <form className="assistant-input" onSubmit={(e) => { e.preventDefault(); send(); }}>
          <input ref={inputRef} className="input" value={text} onChange={(e) => setText(e.target.value)} disabled={busy}
            placeholder={listening ? "Listening…" : "Message, link, or “ask me questions”"} />
          <button type="button" className={`mic ${listening ? "on" : ""}`} style={{ width: 40, height: 40 }} onClick={voice} aria-label="Voice"><Mic size={17} /></button>
          <button className="btn btn-glow btn-icon" style={{ width: 40, height: 40 }} disabled={busy || !text.trim()} aria-label="Send"><ArrowUp size={18} /></button>
        </form>
        {llm && !llm.available && (
          <div className="tiny muted" style={{ padding: "0 16px 12px" }}>
            For full answers install <a href="https://ollama.com" target="_blank" rel="noreferrer" style={{ color: "var(--accent)" }}>Ollama <ExternalLink size={10} /></a> and run <span className="mono">ollama pull qwen2.5:7b</span>.
          </div>
        )}
      </aside>
    </>
  );
}

export function openAssistant() {
  window.dispatchEvent(new Event("apply4me:assistant"));
}
