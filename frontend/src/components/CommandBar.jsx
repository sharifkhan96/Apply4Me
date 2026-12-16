import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { AlarmClock, ArrowUp, Check, Layers, Link2, Mic, Search, Sparkles, X } from "lucide-react";
import { api, API_URL } from "../lib/api";
import { useApp } from "../lib/store";
import { hostOf, presetTimes, toLocalInput, whenLabel } from "../lib/format";
import { StatusChip } from "./ui";

const STEPS = ["Understanding you", "Opening the event", "Matching your profile", "Applying"];
const SpeechRecognition = typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);

const PLACEHOLDERS = [
  "Apply for me to the AI Tinkerers meetup in Berlin…",
  "Paste an event link: lu.ma, Eventbrite, Google Forms, MS Forms…",
  "Make an application for HackZurich 2027…",
  "Register me at https://forms.gle/…",
];

export default function CommandBar({ onDone }) {
  const { toast } = useApp();
  const navigate = useNavigate();
  const [text, setText] = useState("");
  const [batch, setBatch] = useState(false);
  const [busy, setBusy] = useState(false);
  const [step, setStep] = useState(-1);
  const [focus, setFocus] = useState(false);
  const [listening, setListening] = useState(false);
  const [candidates, setCandidates] = useState(null);
  const [batchResults, setBatchResults] = useState(null);
  const [placeholder, setPlaceholder] = useState(0);
  const [scheduleOpen, setScheduleOpen] = useState(false);
  const [scheduledFor, setScheduledFor] = useState(null); // Date | null
  const inputRef = useRef(null);
  const recognitionRef = useRef(null);
  const stepTimer = useRef(null);

  useEffect(() => {
    const t = setInterval(() => setPlaceholder((p) => (p + 1) % PLACEHOLDERS.length), 3800);
    const onKey = (e) => {
      if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
        e.preventDefault();
        inputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => { clearInterval(t); window.removeEventListener("keydown", onKey); };
  }, []);

  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 220)}px`;
  }, [text, batch]);

  function startSteps(from = 0) {
    clearInterval(stepTimer.current);
    setStep(from);
    stepTimer.current = setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 1600);
  }
  function stopSteps() { clearInterval(stepTimer.current); setStep(-1); }

  const when = () => (scheduledFor ? { scheduled_for: scheduledFor.toISOString() } : {});

  function finish(app, extra) {
    stopSteps();
    setBusy(false);
    setText("");
    onDone?.();
    if (app.status === "scheduled") {
      toast(`Scheduled for ${whenLabel(app.scheduled_for)}. You'll get an email when it's done.`);
      setScheduledFor(null);
    }
    if (extra?.already_applied) toast("Heads up: you've already applied to this one before.");
    if (app.status === "submitted") toast(`You're in: ${app.event_title || hostOf(app.url)} 🎉`);
    navigate(`/applications/${app.id}`);
  }

  async function analyzeUrl(url, command) {
    setCandidates(null);
    setBusy(true);
    startSteps(1);
    try {
      const res = await api("/applications/analyze/", { method: "POST", body: { url, command, ...when() } });
      finish(res.application, res);
    } catch (err) {
      stopSteps(); setBusy(false); toast(err.message, "error");
    }
  }

  async function run(value = text) {
    const command = value.trim();
    if (!command || busy) return;
    setCandidates(null);
    setBatchResults(null);
    setBusy(true);
    startSteps(0);
    try {
      if (batch) {
        const targets = command.split(/\s*\n\s*|\s+(?=https?:\/\/)/).filter(Boolean);
        const res = await api("/applications/batch/", { method: "POST", body: { targets, ...when() } });
        stopSteps(); setBusy(false); setText("");
        if (scheduledFor) { toast(`Scheduled ${targets.length} for ${whenLabel(scheduledFor)}.`); setScheduledFor(null); }
        setBatchResults(res.results);
        onDone?.();
        return;
      }
      const res = await api("/apply/", { method: "POST", body: { command, ...when() } });
      if (res.kind === "application") return finish(res.application, res);
      stopSteps(); setBusy(false);
      setCandidates({ query: res.query, items: res.candidates, detail: res.detail, command });
    } catch (err) {
      stopSteps(); setBusy(false); toast(err.message, "error");
    }
  }

  function toggleVoice() {
    if (!SpeechRecognition) return toast("Voice input needs Chrome, Edge or Safari.", "error");
    if (listening) { recognitionRef.current?.stop(); return; }
    const rec = new SpeechRecognition();
    rec.lang = navigator.language || "en-US";
    rec.interimResults = true;
    rec.continuous = false;
    let finalText = "";
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) finalText += t; else interim += t;
      }
      setText((finalText + interim).trim());
    };
    rec.onerror = (e) => { if (e.error !== "no-speech" && e.error !== "aborted") toast(`Voice: ${e.error}`, "error"); };
    rec.onend = () => {
      setListening(false);
      if (finalText.trim()) run(finalText.trim());
    };
    recognitionRef.current = rec;
    setBatch(false);
    setListening(true);
    rec.start();
  }

  const stateClass = [focus && "focus", busy && "busy", listening && "listening"].filter(Boolean).join(" ");

  return (
    <div>
      <div className={`command-wrap ${stateClass}`}>
        <form className="command" onSubmit={(e) => { e.preventDefault(); run(); }}>
          {batch ? <Layers size={20} className="lead-icon" /> : <Sparkles size={20} className="lead-icon" />}
          <textarea
            ref={inputRef}
            rows={batch ? 3 : 1}
            value={text}
            disabled={busy}
            placeholder={listening ? "Listening… say “apply for me to …”" :
              scheduledFor ? `Which event should I apply to ${whenLabel(scheduledFor).toLowerCase()}?` :
              batch ? "Paste several event links, one per line" : PLACEHOLDERS[placeholder]}
            onChange={(e) => setText(e.target.value)}
            onFocus={() => setFocus(true)}
            onBlur={() => setFocus(false)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (!batch ? !e.shiftKey : e.metaKey || e.ctrlKey)) { e.preventDefault(); run(); }
            }}
            aria-label="Tell Apply4Me which event"
          />
          <div className="command-actions">
            {scheduledFor && (
              <span className="chip violet" style={{ height: 30, alignSelf: "center" }}>
                <AlarmClock size={13} />{whenLabel(scheduledFor)}
                <X size={13} style={{ cursor: "pointer" }} onClick={() => setScheduledFor(null)} aria-label="Clear schedule" />
              </span>
            )}
            <button type="button" className={`mic ${listening ? "on" : ""}`} onClick={toggleVoice}
              title="Speak your request" aria-label="Voice input">
              <Mic size={19} />
            </button>
            <button type="submit" className="btn btn-glow btn-icon" style={{ width: 44, height: 44 }}
              disabled={busy || !text.trim()} aria-label="Apply">
              {busy ? <span className="spinner" /> : scheduledFor ? <AlarmClock size={19} /> : <ArrowUp size={20} strokeWidth={2.5} />}
            </button>
          </div>
        </form>
      </div>

      {step >= 0 ? (
        <div className="steps">
          {STEPS.map((label, i) => (
            <div key={label} className={`step ${i < step ? "done" : i === step ? "active" : ""}`}>
              <span className="ring">{i < step && <Check size={10} strokeWidth={4} />}</span>{label}
            </div>
          ))}
        </div>
      ) : (
        <div className="command-foot">
          <button type="button" className={`suggestion ${scheduleOpen || scheduledFor ? "on" : ""}`}
            onClick={() => setScheduleOpen((o) => !o)}>
            <AlarmClock size={14} />{scheduledFor ? whenLabel(scheduledFor) : "Schedule"}
          </button>
          <button type="button" className="suggestion" onClick={() => setBatch((b) => !b)}>
            <Layers size={14} />{batch ? "Single event" : "Batch apply"}
          </button>
          <button type="button" className="suggestion"
            onClick={() => run(`Apply for me to ${API_URL}/demo/event/`)}>
            <Sparkles size={14} />Try the demo event
          </button>
          <span className="tiny muted row" style={{ gap: 6 }}>
            <span className="kbd">/</span> to focus · <span className="kbd">{batch ? "⌘ ↵" : "↵"}</span> to apply
          </span>
        </div>
      )}

      {scheduleOpen && step < 0 && (
        <div className="card pad fade-in schedule-pop">
          <div className="row" style={{ marginBottom: 12 }}>
            <AlarmClock size={16} className="muted" />
            <div className="h3">Apply automatically later</div>
            <span className="spacer" />
            <button className="btn btn-ghost btn-icon btn-sm" onClick={() => setScheduleOpen(false)} aria-label="Close"><X size={16} /></button>
          </div>
          <p className="small soft" style={{ margin: "0 0 14px" }}>
            Pick when registration opens. Apply4Me applies at that moment, retries for an hour if the form isn't live yet,
            and emails you the result. You can close the tab.
          </p>
          <div className="row wrap" style={{ gap: 8 }}>
            {presetTimes().map(([label, d]) => (
              <button key={label} type="button" className={`suggestion ${scheduledFor && Math.abs(scheduledFor - d) < 60000 ? "on" : ""}`}
                onClick={() => { setScheduledFor(d); setScheduleOpen(false); inputRef.current?.focus(); }}>{label}</button>
            ))}
            <input type="datetime-local" className="input" style={{ width: "auto", height: 36, borderRadius: 99 }}
              min={toLocalInput(new Date())} value={scheduledFor ? toLocalInput(scheduledFor) : ""}
              onChange={(e) => e.target.value && setScheduledFor(new Date(e.target.value))} aria-label="Pick date and time" />
          </div>
        </div>
      )}

      {candidates && (
        <div className="card pad fade-in" style={{ maxWidth: 720, margin: "24px auto 0", textAlign: "left" }}>
          <div className="row" style={{ marginBottom: 14 }}>
            <Search size={16} className="muted" />
            <div className="h3">Which “{candidates.query}” did you mean?</div>
            <span className="spacer" />
            <button className="btn btn-ghost btn-icon btn-sm" onClick={() => setCandidates(null)} aria-label="Close"><X size={16} /></button>
          </div>
          {candidates.items.length === 0 ? (
            <p className="soft small" style={{ margin: 0 }}>
              {candidates.detail || "I couldn't find that event."} Paste the event link and I'll take it from there.
              <br /><span className="muted">Tip: set a SEARCH_API_KEY on the server for reliable name search.</span>
            </p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {candidates.items.map((c) => (
                <button key={c.url} className="candidate" onClick={() => analyzeUrl(c.url, candidates.command)}>
                  <span className="favicon">
                    <img src={`https://www.google.com/s2/favicons?domain=${hostOf(c.url)}&sz=64`} alt="" />
                  </span>
                  <span style={{ flex: 1, minWidth: 0 }}>
                    <span className="h3" style={{ display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{c.title}</span>
                    <span className="tiny muted" style={{ display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {hostOf(c.url)} · {c.snippet}
                    </span>
                  </span>
                  <span className="btn btn-soft btn-sm">{scheduledFor ? "Schedule here" : "Apply here"}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {batchResults && (
        <div className="card pad fade-in" style={{ maxWidth: 720, margin: "24px auto 0", textAlign: "left" }}>
          <div className="row" style={{ marginBottom: 10 }}>
            <Layers size={16} className="muted" /><div className="h3">Batch results</div><span className="spacer" />
            <button className="btn btn-ghost btn-icon btn-sm" onClick={() => setBatchResults(null)} aria-label="Close"><X size={16} /></button>
          </div>
          {batchResults.map((r, i) => (
            <div key={i} className="mini-event" style={{ cursor: r.application ? "pointer" : "default" }}
              onClick={() => r.application && navigate(`/applications/${r.application.id}`)}>
              <Link2 size={16} className="muted" />
              <span style={{ flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {r.application?.event_title || r.target}
              </span>
              {r.application ? <StatusChip status={r.application.status} /> : <span className="chip red">{r.error}</span>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
