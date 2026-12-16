import { useEffect, useRef, useState } from "react";
import { MessageSquareText, Pencil, Plus, Sparkles, Trash2, X } from "lucide-react";
import { api } from "../lib/api";
import { useApp } from "../lib/store";
import { Empty } from "../components/ui";

const PLACEHOLDERS = ["{first_name}", "{full_name}", "{event_title}", "{university}", "{company}", "{job_title}", "{field_of_study}"];
const STARTERS = [
  ["Why do you want to attend?", "I'm {first_name}, studying {field_of_study} at {university}. I'd love to join {event_title} to meet people building in this space and learn from the talks."],
  ["How did you hear about this event?", "Through friends and the community."],
  ["I agree to the code of conduct", "yes"],
];

export default function Answers() {
  const { toast } = useApp();
  const [answers, setAnswers] = useState(null);
  const [editing, setEditing] = useState(null);
  const answerRef = useRef(null);
  const [drafting, setDrafting] = useState(false);

  async function draft() {
    setDrafting(true);
    try {
      const res = await api("/assistant/draft/", { method: "POST", body: { question: editing.question } });
      setEditing((e) => ({ ...e, answer: res.draft }));
    } catch (err) { toast(err.message, "error"); } finally { setDrafting(false); }
  }

  const load = () => api("/answers/").then(setAnswers);
  useEffect(() => { load().catch((e) => toast(e.message, "error")); }, []);

  async function save(e) {
    e.preventDefault();
    try {
      const body = { question: editing.question, answer: editing.answer };
      if (editing.id) await api(`/answers/${editing.id}/`, { method: "PATCH", body });
      else await api("/answers/", { method: "POST", body });
      setEditing(null); load(); toast("Saved ✓");
    } catch (err) { toast(err.message, "error"); }
  }

  async function remove(a) {
    await api(`/answers/${a.id}/`, { method: "DELETE" });
    load();
  }

  function insert(token) {
    const el = answerRef.current;
    const start = el?.selectionStart ?? editing.answer.length;
    const next = editing.answer.slice(0, start) + token + editing.answer.slice(el?.selectionEnd ?? start);
    setEditing({ ...editing, answer: next });
    requestAnimationFrame(() => { el?.focus(); el?.setSelectionRange(start + token.length, start + token.length); });
  }

  return (
    <main className="page narrow">
      <div className="section-head fade-in" style={{ marginTop: 12 }}>
        <div>
          <div className="eyebrow">Your answer library</div>
          <h1 className="display" style={{ fontSize: 52 }}>Saved <em>answers</em></h1>
          <p className="soft" style={{ margin: "8px 0 0", maxWidth: 520 }}>
            Answers to the custom questions events love to ask. Apply4Me matches them to similar questions and fills in the placeholders.
          </p>
        </div>
        <button className="btn btn-primary" onClick={() => setEditing({ question: "", answer: "" })}><Plus size={16} />New</button>
      </div>

      {editing && (
        <form className="card pad fade-in" onSubmit={save} style={{ marginBottom: 20 }}>
          <div className="row" style={{ marginBottom: 14 }}>
            <div className="h3">{editing.id ? "Edit answer" : "New answer"}</div><span className="spacer" />
            <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={() => setEditing(null)}><X size={16} /></button>
          </div>
          <div className="field"><label>Question</label>
            <input className="input" required value={editing.question} placeholder="Why do you want to attend?"
              onChange={(e) => setEditing({ ...editing, question: e.target.value })} /></div>
          <div className="field" style={{ marginTop: 14 }}><label>Answer</label>
            <textarea ref={answerRef} className="textarea" required rows={4} value={editing.answer}
              onChange={(e) => setEditing({ ...editing, answer: e.target.value })} /></div>
          <div className="row wrap" style={{ marginTop: 10, gap: 6 }}>
            <span className="tiny muted">Insert:</span>
            {PLACEHOLDERS.map((p) => <button type="button" key={p} className="code-pill" onClick={() => insert(p)}>{p}</button>)}
            <span className="spacer" />
            <button type="button" className="btn btn-soft btn-sm" disabled={!editing.question || drafting} onClick={draft}>
              {drafting ? <span className="spinner" /> : <Sparkles size={14} />}Draft with AI
            </button>
          </div>
          <div className="row" style={{ marginTop: 18, justifyContent: "flex-end" }}>
            <button className="btn btn-primary">Save answer</button>
          </div>
        </form>
      )}

      {!answers ? <div className="skeleton" style={{ height: 200 }} /> : answers.length === 0 && !editing ? (
        <>
          <Empty icon={MessageSquareText} title="No saved answers yet">
            When you answer a new question on the review screen, tick <b>remember</b> and it lands here. Or start with these:
          </Empty>
          <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 16 }}>
            {STARTERS.map(([q, a]) => (
              <button key={q} className="candidate" onClick={() => setEditing({ question: q, answer: a })}>
                <Plus size={16} className="muted" /><span style={{ flex: 1 }}><b>{q}</b><br /><span className="tiny muted">{a}</span></span>
              </button>
            ))}
          </div>
        </>
      ) : (
        <div className="grid-2">
          {answers.map((a) => (
            <div key={a.id} className="card flat answer-card fade-in">
              <div className="q">{a.question}</div>
              <div className="a">{a.answer}</div>
              <div className="row" style={{ marginTop: 4 }}>
                <span className="chip">{a.use_count ? `Used ${a.use_count}×` : "Not used yet"}</span>
                <span className="spacer" />
                <button className="btn btn-ghost btn-icon btn-sm" onClick={() => setEditing(a)} title="Edit"><Pencil size={15} /></button>
                <button className="btn btn-ghost btn-icon btn-sm" onClick={() => remove(a)} title="Delete"><Trash2 size={15} /></button>
              </div>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}
