import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import {
  AlarmClock, AlertTriangle, Ban, ArrowLeft, Bookmark, CalendarDays, CalendarPlus, CheckCircle2, ExternalLink, FileText, Globe,
  Info, MapPin, RefreshCw, Save, Send, Sparkles, Star, Trash2, XCircle,
} from "lucide-react";
import { api, download } from "../lib/api";
import { useApp } from "../lib/store";
import { countdown, eventDate, hostOf, relative, toLocalInput, whenLabel } from "../lib/format";
import { Cover, StatusChip } from "../components/ui";

const SOURCE = {
  profile: ["violet", "From profile"],
  saved: ["blue", "Saved answer"],
  you: ["green", "Your answer"],
};

function empty(v) { return v === null || v === undefined || v === "" || (Array.isArray(v) && v.length === 0); }

function DraftButton({ question, eventTitle, onDraft }) {
  const { toast } = useApp();
  const [busy, setBusy] = useState(false);
  async function draft() {
    setBusy(true);
    try {
      const res = await api("/assistant/draft/", { method: "POST", body: { question, event_title: eventTitle } });
      onDraft(res.draft);
      toast("Drafted from your profile. Read it before sending.");
    } catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  }
  return (
    <button type="button" className="btn btn-soft btn-sm draft-btn" onClick={draft} disabled={busy}>
      {busy ? <span className="spinner" /> : <Sparkles size={14} />}Draft with AI
    </button>
  );
}

function FieldInput({ field, value, onChange, profile, eventTitle }) {
  const opts = field.options || [];
  switch (field.type) {
    case "textarea":
      return (
        <div style={{ position: "relative" }}>
          <textarea className="textarea" value={value ?? ""} onChange={(e) => onChange(e.target.value)} />
          <DraftButton question={field.label || field.name} eventTitle={eventTitle} onDraft={onChange} />
        </div>
      );
    case "select":
      return (
        <select className="select" value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
          {!opts.some((o) => o.value === "") && <option value="">Choose…</option>}
          {opts.map((o) => <option key={o.value} value={o.value}>{o.label || o.value}</option>)}
        </select>
      );
    case "radio":
      return (
        <div className="choices">
          {opts.map((o) => (
            <label key={o.value} className={`choice ${String(value) === String(o.value) ? "on" : ""}`}>
              <input type="radio" checked={String(value) === String(o.value)} onChange={() => onChange(o.value)} />
              {o.label || o.value}
            </label>
          ))}
        </div>
      );
    case "checkbox_group": {
      const list = Array.isArray(value) ? value.map(String) : [];
      return (
        <div className="choices">
          {opts.map((o) => {
            const on = list.includes(String(o.value));
            return (
              <label key={o.value} className={`choice ${on ? "on" : ""}`}>
                <input type="checkbox" checked={on}
                  onChange={() => onChange(on ? list.filter((v) => v !== String(o.value)) : [...list, String(o.value)])} />
                {o.label || o.value}
              </label>
            );
          })}
        </div>
      );
    }
    case "checkbox":
      return (
        <label className={`choice ${value ? "on" : ""}`} style={{ alignSelf: "flex-start" }}>
          <input type="checkbox" checked={!!value} onChange={(e) => onChange(e.target.checked)} />
          {value ? "Yes" : "Tick to confirm"}
        </label>
      );
    case "file":
      return profile?.cv_name ? (
        <div className="row small soft"><FileText size={16} />Your CV <b>{profile.cv_name}</b> will be attached.</div>
      ) : (
        <div className="row small" style={{ color: "var(--amber)" }}><AlertTriangle size={16} />
          No CV yet. <Link to="/profile#cv" style={{ textDecoration: "underline" }}>Upload one in your profile</Link></div>
      );
    default: {
      const type = ["email", "tel", "url", "number", "date", "time"].includes(field.type) ? field.type : "text";
      return <input className="input" type={type} value={value ?? ""} placeholder={field.placeholder || ""}
        onChange={(e) => onChange(e.target.value)} />;
    }
  }
}

export default function ApplicationDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { profile, toast } = useApp();
  const [app, setApp] = useState(null);
  const [values, setValues] = useState({});
  const [edited, setEdited] = useState({});
  const [remember, setRemember] = useState({});
  const [busy, setBusy] = useState("");
  const [notes, setNotes] = useState("");
  const [rescheduling, setRescheduling] = useState(false);
  const [newWhen, setNewWhen] = useState("");
  const [, tick] = useState(0);

  useEffect(() => {
    setApp(null); setEdited({}); setRemember({});
    api(`/applications/${id}/`).then((a) => {
      setApp(a);
      setNotes(a.notes || "");
      setValues(Object.fromEntries(a.fields.map((f) => [f.key, f.value])));
    }).catch((e) => { toast(e.message, "error"); navigate("/applications"); });
  }, [id, navigate, toast]);

  useEffect(() => {
    if (!app || !["scheduled", "running"].includes(app.status)) return;
    const t = setInterval(() => {
      tick((n) => n + 1);
      const due = app.status === "running" || new Date(app.scheduled_for) <= new Date();
      if (due) api(`/applications/${app.id}/`).then((a) => {
        if (a.status !== app.status) { setApp(a); setValues(Object.fromEntries(a.fields.map((f) => [f.key, f.value]))); }
      }).catch(() => {});
    }, 10000);
    return () => clearInterval(t);
  }, [app]);

  const missing = useMemo(() => (app?.fields || []).filter(
    (f) => f.required && f.type !== "file" && empty(values[f.key])), [app, values]);

  if (!app) {
    return <main className="page narrow"><div className="skeleton" style={{ height: 240, marginTop: 20 }} />
      <div className="skeleton" style={{ height: 400, marginTop: 20 }} /></main>;
  }

  const d = eventDate(app.event_start);
  const submitted = app.status === "submitted";
  const scheduled = app.status === "scheduled";
  const canSubmit = app.fields.length > 0 && !["needs_browser", "autofilled", "running", "cancelled"].includes(app.status);
  const filled = app.fields.filter((f) => !empty(values[f.key]) && f.type !== "file").length;

  function change(field, v) {
    setValues((s) => ({ ...s, [field.key]: v }));
    setEdited((s) => ({ ...s, [field.key]: true }));
    if (field.source === "none" || field.consent) setRemember((s) => ({ ...s, [field.key]: s[field.key] ?? true }));
  }

  async function submit(force = false) {
    setBusy("submit");
    try {
      const changed = Object.fromEntries(Object.keys(edited).map((k) => [k, values[k]]));
      const res = await api(`/applications/${app.id}/submit/`, {
        method: "POST",
        body: { values: changed, remember: Object.keys(remember).filter((k) => remember[k] && edited[k]), force },
      });
      setApp(res); setEdited({}); setRemember({});
      setValues(Object.fromEntries(res.fields.map((f) => [f.key, f.value])));
      toast(res.status === "submitted" ? "Application sent 🎉" : res.message, res.status === "submitted" ? "default" : "error");
    } catch (e) {
      toast(e.message, "error");
    } finally { setBusy(""); }
  }

  async function saveAnswers() {
    setBusy("save");
    try {
      const changed = Object.fromEntries(Object.keys(edited).map((k) => [k, values[k]]));
      const res = await api(`/applications/${app.id}/prepare/`, {
        method: "POST", body: { values: changed, remember: Object.keys(remember).filter((k) => remember[k] && edited[k]) },
      });
      setApp(res); setEdited({}); setRemember({});
      toast("Answers saved. They'll be used at the scheduled time.");
    } catch (e) { toast(e.message, "error"); } finally { setBusy(""); }
  }

  async function reschedule() {
    if (!newWhen) return;
    try {
      const res = await api(`/applications/${app.id}/reschedule/`, { method: "POST", body: { scheduled_for: new Date(newWhen).toISOString() } });
      setApp(res); setRescheduling(false);
      toast(`Scheduled for ${whenLabel(res.scheduled_for)}.`);
    } catch (e) { toast(e.message, "error"); }
  }

  async function cancelSchedule() {
    if (!window.confirm("Cancel this scheduled application? Nothing will be sent.")) return;
    const res = await api(`/applications/${app.id}/cancel/`, { method: "POST" });
    setApp(res); toast("Cancelled.");
  }

  async function rescan() {
    setBusy("refresh");
    try {
      const res = await api(`/applications/${app.id}/refresh/`, { method: "POST" });
      navigate(`/applications/${res.application.id}`);
      toast("Re-scanned with your latest profile.");
    } catch (e) { toast(e.message, "error"); } finally { setBusy(""); }
  }

  async function remove() {
    if (!window.confirm("Delete this application from your history? (This doesn't cancel it on the event site.)")) return;
    await api(`/applications/${app.id}/`, { method: "DELETE" });
    toast("Deleted.");
    navigate("/applications");
  }

  async function patch(body) {
    const res = await api(`/applications/${app.id}/`, { method: "PATCH", body });
    setApp((a) => ({ ...a, ...res }));
  }

  return (
    <main className="page narrow">
      <div className="row" style={{ marginBottom: 18 }}>
        <Link to="/applications" className="btn btn-ghost btn-sm"><ArrowLeft size={15} />Events</Link>
        <span className="spacer" />
        <button className="btn btn-ghost btn-icon btn-sm" title="Favorite" onClick={() => patch({ is_favorite: !app.is_favorite })}>
          <Star size={16} fill={app.is_favorite ? "currentColor" : "none"} style={{ color: app.is_favorite ? "var(--accent-3)" : undefined }} />
        </button>
        <button className="btn btn-ghost btn-icon btn-sm" title="Re-scan with latest profile" onClick={rescan} disabled={!!busy}>
          {busy === "refresh" ? <span className="spinner" /> : <RefreshCw size={16} />}
        </button>
        <button className="btn btn-ghost btn-icon btn-sm" title="Delete" onClick={remove}><Trash2 size={16} /></button>
      </div>

      <section className="event-hero fade-in">
        <Cover app={app} />
        <div>
          <div className="row wrap" style={{ gap: 8 }}>
            <StatusChip status={app.status} />
            <span className="chip"><Globe size={12} />{app.platform_label}</span>
          </div>
          <h1 className="display" style={{ fontSize: "clamp(34px,5vw,48px)", margin: "14px 0 18px" }}>
            {app.event_title || hostOf(app.url)}
          </h1>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {d && (
              <div className="fact"><div className="icon-box"><CalendarDays size={18} /></div>
                <div><div className="h3">{d.long}</div><div className="small muted">{d.time}</div></div></div>
            )}
            {app.event_location && (
              <div className="fact"><div className="icon-box"><MapPin size={18} /></div>
                <div className="h3" style={{ fontWeight: 500 }}>{app.event_location}</div></div>
            )}
          </div>
          <div className="row wrap" style={{ marginTop: 20 }}>
            <a href={app.url} target="_blank" rel="noreferrer" className="btn btn-soft btn-sm"><ExternalLink size={14} />Open event page</a>
            {app.event_start && (
              <button className="btn btn-soft btn-sm" onClick={() => download(`/applications/${app.id}/ics/`, `event-${app.id}.ics`)}>
                <CalendarPlus size={14} />Add to calendar
              </button>
            )}
          </div>
        </div>
      </section>

      <div style={{ marginTop: 28, display: "flex", flexDirection: "column", gap: 10 }}>
        {scheduled && (
          <div className="card pad fade-in" style={{ borderColor: "color-mix(in srgb, var(--accent) 30%, transparent)" }}>
            <div className="row wrap" style={{ gap: 14 }}>
              <div className="icon-box" style={{ width: 44, height: 44, borderRadius: 14, display: "grid", placeItems: "center",
                color: "#fff", background: "linear-gradient(135deg,var(--accent),var(--accent-2))" }}><AlarmClock size={20} /></div>
              <div style={{ flex: 1, minWidth: 200 }}>
                <div className="row" style={{ gap: 8 }}><span className="pulse-dot" /><span className="small soft">Applies automatically</span></div>
                <div className="countdown" style={{ marginTop: 6 }}>{whenLabel(app.scheduled_for)}</div>
                <div className="small muted" style={{ marginTop: 4 }}>
                  {countdown(app.scheduled_for)} · {app.notify_email ? `result emailed to ${profile?.email || "you"}` : "no email"}
                  {app.attempts > 0 && ` · attempt ${app.attempts}`}
                </div>
              </div>
              <div className="row wrap">
                <button className="btn btn-soft btn-sm" onClick={() => { setNewWhen(toLocalInput(app.scheduled_for)); setRescheduling((r) => !r); }}>
                  <CalendarDays size={14} />Reschedule</button>
                <button className="btn btn-ghost btn-sm" onClick={cancelSchedule}><Ban size={14} />Cancel</button>
              </div>
            </div>
            {rescheduling && (
              <div className="row wrap" style={{ marginTop: 16, gap: 8 }}>
                <input type="datetime-local" className="input" style={{ width: "auto" }} min={toLocalInput(new Date())}
                  value={newWhen} onChange={(e) => setNewWhen(e.target.value)} />
                <button className="btn btn-primary btn-sm" onClick={reschedule}>Save time</button>
              </div>
            )}
            {app.message && <div className="small soft" style={{ marginTop: 14 }}>{app.message}</div>}
          </div>
        )}
        {app.status === "running" && (
          <div className="banner blue fade-in"><span className="spinner" />
            <div className="banner-body"><b>Applying right now…</b> This page updates by itself.</div></div>
        )}
        {app.status === "cancelled" && (
          <div className="banner fade-in" style={{ background: "var(--bg-sunken)" }}><Ban size={18} />
            <div className="banner-body" style={{ flex: 1 }}><b>Cancelled.</b> Nothing was sent.</div>
            <button className="btn btn-soft btn-sm" onClick={() => { setNewWhen(toLocalInput(new Date(Date.now() + 3600e3))); setRescheduling(true); }}>Schedule again</button>
          </div>
        )}
        {app.status === "cancelled" && rescheduling && (
          <div className="row wrap" style={{ gap: 8 }}>
            <input type="datetime-local" className="input" style={{ width: "auto" }} min={toLocalInput(new Date())}
              value={newWhen} onChange={(e) => setNewWhen(e.target.value)} />
            <button className="btn btn-primary btn-sm" onClick={reschedule}>Schedule</button>
          </div>
        )}
        {submitted && (
          <div className="banner green fade-in"><CheckCircle2 size={18} />
            <div className="banner-body"><b>You're in.</b> Submitted {relative(app.submitted_at)}. {app.message}</div></div>
        )}
        {app.status === "failed" && (
          <div className="banner red fade-in"><XCircle size={18} />
            <div className="banner-body"><b>That didn't go through.</b> {app.message} You can fix the answers below and try again,
              or open the page and use the <Link to="/settings" style={{ textDecoration: "underline" }}>autofill bookmarklet</Link>.</div></div>
        )}
        {app.status === "needs_browser" && (
          <div className="banner blue fade-in"><Info size={18} />
            <div className="banner-body"><b>Finish this one in your browser.</b> {app.message} Open the event page, then click your
              <Link to="/settings" style={{ textDecoration: "underline", marginLeft: 4 }}>Apply4Me bookmarklet</Link> to fill it in instantly.</div></div>
        )}
        {app.status === "autofilled" && (
          <div className="banner blue fade-in"><Bookmark size={18} />
            <div className="banner-body"><b>Filled in your browser.</b> {app.message}</div></div>
        )}
        {!submitted && missing.length > 0 && canSubmit && (
          <div className="banner amber fade-in"><AlertTriangle size={18} />
            <div className="banner-body"><b>{missing.length} question{missing.length > 1 ? "s" : ""} need{missing.length > 1 ? "" : "s"} you{scheduled ? ` before ${whenLabel(app.scheduled_for)}` : ""}.</b> Everything
              else is filled from your profile. Tick “remember” and you won't be asked again.</div></div>
        )}
      </div>

      {app.fields.length > 0 && (
        <section className="card pad section fade-in" style={{ marginTop: 20 }}>
          <div className="row" style={{ marginBottom: 4 }}>
            <div className="h2" style={{ fontSize: 26 }}>The form</div>
            <span className="spacer" />
            <span className="small muted">{filled} of {app.fields.filter((f) => f.type !== "file").length} answered</span>
          </div>
          {app.fields.map((f) => {
            const isMissing = f.required && f.type !== "file" && empty(values[f.key]);
            const src = edited[f.key] ? SOURCE.you : SOURCE[f.source];
            return (
              <div key={f.key} className={`qa ${isMissing ? "missing" : ""}`}>
                <div className="qa-head">
                  <span className="q">{f.label || f.name}{f.required && <span className="req"> *</span>}</span>
                  {src && !empty(values[f.key]) && <span className={`chip ${src[0]}`}>{src[1]}</span>}
                  {isMissing && <span className="chip amber">Needs answer</span>}
                  <span className="spacer" />
                  {edited[f.key] && f.type !== "file" && !empty(values[f.key]) && (
                    <label className="remember">
                      <input type="checkbox" checked={!!remember[f.key]}
                        onChange={(e) => setRemember((s) => ({ ...s, [f.key]: e.target.checked }))} />
                      Remember for next time
                    </label>
                  )}
                </div>
                {f.description && <div className="hint">{f.description}</div>}
                <FieldInput field={f} value={values[f.key]} profile={profile} eventTitle={app.event_title} onChange={(v) => change(f, v)} />
              </div>
            );
          })}
        </section>
      )}

      <section className="card pad section fade-in" style={{ marginTop: 20 }}>
        <div className="h3" style={{ marginBottom: 10 }}>Private notes</div>
        <textarea className="textarea" placeholder="Who you want to meet, what to bring, follow-ups…" value={notes}
          onChange={(e) => setNotes(e.target.value)} onBlur={() => notes !== (app.notes || "") && patch({ notes }).then(() => toast("Notes saved."))} />
      </section>

      {canSubmit && (
        <div className="sticky-bar">
          <div className="small" style={{ flex: 1 }}>
            {scheduled ? <span className="soft">{missing.length ? <>Answer <b>{missing.length}</b> more before it runs.</> :
              <><b style={{ color: "var(--ink)" }}>All set.</b> Applies {countdown(app.scheduled_for)}.</>}</span>
              : submitted ? <span className="soft">Already submitted. You can send it again if the host asked you to.</span>
              : missing.length ? <span className="soft">Answer <b>{missing.length}</b> more to send.</span>
                : <span className="soft"><b style={{ color: "var(--ink)" }}>Ready.</b> {filled} answers filled for you.</span>}
          </div>
          {scheduled && (
            <>
              <button className="btn btn-ghost btn-sm" disabled={busy === "submit" || missing.length > 0}
                onClick={() => window.confirm("Apply right now instead of waiting?") && submit(false)}>Apply now instead</button>
              <button className="btn btn-glow" disabled={busy === "save" || !Object.keys(edited).length} onClick={saveAnswers}>
                {busy === "save" ? <span className="spinner" /> : <Save size={16} />}Save answers
              </button>
            </>
          )}
          {!scheduled && <button className="btn btn-glow" disabled={busy === "submit" || missing.length > 0}
            onClick={() => submit(submitted)}>
            {busy === "submit" ? <><span className="spinner" />Applying…</> : <><Send size={16} />{submitted ? "Submit again" : "Apply now"}</>}
          </button>}
        </div>
      )}
    </main>
  );
}
