import { useEffect, useMemo, useState } from "react";
import { AlarmClock, ArrowRight, BellRing, ExternalLink, Pause, Plane, Play, Plus, RefreshCw, Scissors, TrainFront, Trash2 } from "lucide-react";
import { api } from "../lib/api";
import { useApp } from "../lib/store";
import { relative, toLocalInput, whenLabel } from "../lib/format";
import { Empty } from "../components/ui";

const KINDS = {
  release: { label: "Release alert", icon: BellRing, color: "#e0559b" },
  flight: { label: "Flight deal", icon: Plane, color: "#4f7cff" },
  rail: { label: "Train", icon: TrainFront, color: "#1f9d6b" },
};
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const TZ = Intl.DateTimeFormat().resolvedOptions().timeZone || "Europe/London";
const plusDays = (n) => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);

function Sparkline({ history }) {
  const pts = (history || []).map((h) => Number(h.price));
  if (pts.length < 2) return null;
  const w = 140, h = 36, min = Math.min(...pts), max = Math.max(...pts), span = max - min || 1;
  const d = pts.map((p, i) => `${i ? "L" : "M"}${(i / (pts.length - 1)) * w},${h - 4 - ((p - min) / span) * (h - 8)}`).join(" ");
  return (
    <svg width={w} height={h} aria-label="Price history">
      <defs><linearGradient id="sl" x1="0" x2="1"><stop offset="0" stopColor="#7c5cff" /><stop offset="1" stopColor="#e0559b" /></linearGradient></defs>
      <path d={d} fill="none" stroke="url(#sl)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function describe(w) {
  const p = w.params || {};
  if (w.kind === "release") {
    if (p.repeat === "monthly") return `Every month on day ${p.days.join(" & ")} at ${p.time}`;
    if (p.repeat === "weekly") return `Every ${p.days.map((d) => WEEKDAYS[d]).join(", ")} at ${p.time}`;
    return p.at ? whenLabel(p.at) : "";
  }
  if (w.kind === "flight") {
    return `${p.origins.join("/")} → ${p.destinations.join("/")} · ${p.depart_date}${p.flex_days ? ` ±${p.flex_days}d` : ""}` +
      `${p.return_date ? ` · back ${p.return_date}` : ""}${p.max_price ? ` · target ${p.max_price}` : ""}`;
  }
  return `${p.origin} → ${p.destination} · ${p.travel_date}${p.stations?.length ? ` · via ${p.stations.slice(1, -1).join(", ") || "direct"}` : ""}`;
}

function NewWatch({ status, onCreated }) {
  const { toast } = useApp();
  const [kind, setKind] = useState("release");
  const [busy, setBusy] = useState(false);
  const [f, setF] = useState({
    title: "", url: "", repeat: "monthly", days: [1, 15], time: "11:00", at: toLocalInput(new Date(Date.now() + 864e5)),
    lead_minutes: 0, origins: "LHR, LGW", destinations: "", depart_date: plusDays(45), return_date: "", flex_days: 2,
    max_price: "", check_every_hours: 6, origin: "", destination: "", travel_date: plusDays(100), stations: "", railcard: "",
  });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === "number" ? e.target.value : e.target.value });
  const toggleDay = (d) => setF({ ...f, days: f.days.includes(d) ? f.days.filter((x) => x !== d) : [...f.days, d].sort((a, b) => a - b) });

  async function create(e) {
    e.preventDefault();
    setBusy(true);
    let params, title = f.title.trim();
    if (kind === "release") {
      params = f.repeat === "none" ? { repeat: "none", at: new Date(f.at).toISOString(), tz: TZ }
        : { repeat: f.repeat, days: f.days, time: f.time, tz: TZ };
      params.lead_minutes = Number(f.lead_minutes) || 0;
      title ||= "Registration opens";
    } else if (kind === "flight") {
      params = { origins: f.origins, destinations: f.destinations, depart_date: f.depart_date, return_date: f.return_date || null,
        flex_days: Number(f.flex_days), max_price: f.max_price || null, check_every_hours: Number(f.check_every_hours) };
      title ||= `${f.origins.split(",")[0].trim().toUpperCase()} → ${f.destinations.split(",")[0].trim().toUpperCase()}`;
    } else {
      params = { origin: f.origin, destination: f.destination, travel_date: f.travel_date, stations: f.stations, railcard: f.railcard };
      title ||= `${f.origin} → ${f.destination}`;
    }
    try {
      await api("/watches/", { method: "POST", body: { kind, title, url: kind === "release" ? f.url : "", params } });
      toast("Watch created ✓");
      onCreated();
    } catch (err) { toast(err.message, "error"); } finally { setBusy(false); }
  }

  return (
    <form className="card pad fade-in" onSubmit={create}>
      <div className="tabs" style={{ marginBottom: 18 }}>
        {Object.entries(KINDS).map(([k, v]) => (
          <button type="button" key={k} className={kind === k ? "on" : ""} onClick={() => setKind(k)}>
            <span className="row" style={{ gap: 6 }}><v.icon size={14} />{v.label}</span>
          </button>
        ))}
      </div>

      {kind === "release" && (
        <div className="form-grid">
          <div className="field full"><label>What opens?</label>
            <input className="input" value={f.title} onChange={set("title")} placeholder="Bike project applications" /></div>
          <div className="field full"><label>Link (optional)</label>
            <input className="input" type="url" value={f.url} onChange={set("url")} placeholder="https://…" /></div>
          <div className="field full"><label>When</label>
            <div className="choices">
              {[["monthly", "Monthly"], ["weekly", "Weekly"], ["none", "Once"]].map(([v, l]) => (
                <label key={v} className={`choice ${f.repeat === v ? "on" : ""}`}>
                  <input type="radio" checked={f.repeat === v}
                    onChange={() => setF({ ...f, repeat: v, days: v === "weekly" ? [0] : v === "monthly" ? [1, 15] : f.days })} />{l}
                </label>
              ))}
            </div>
          </div>
          {f.repeat === "monthly" && (
            <div className="field full"><label>Days of the month</label>
              <div className="day-grid">
                {Array.from({ length: 31 }, (_, i) => i + 1).map((d) => (
                  <button type="button" key={d} className={`day ${f.days.includes(d) ? "on" : ""}`} onClick={() => toggleDay(d)}>{d}</button>
                ))}
              </div>
            </div>
          )}
          {f.repeat === "weekly" && (
            <div className="field full"><label>Days</label>
              <div className="choices">{WEEKDAYS.map((d, i) => (
                <button type="button" key={d} className={`day ${f.days.includes(i) ? "on" : ""}`} style={{ width: 52 }} onClick={() => toggleDay(i)}>{d}</button>
              ))}</div>
            </div>
          )}
          {f.repeat === "none" ? (
            <div className="field"><label>Date & time</label><input className="input" type="datetime-local" value={f.at} onChange={set("at")} /></div>
          ) : (
            <div className="field"><label>Time</label><input className="input" type="time" value={f.time} onChange={set("time")} /></div>
          )}
          <div className="field"><label>Email me</label>
            <select className="select" value={f.lead_minutes} onChange={set("lead_minutes")}>
              <option value={0}>At that exact minute</option><option value={2}>2 minutes before</option>
              <option value={5}>5 minutes before</option><option value={15}>15 minutes before</option>
            </select></div>
        </div>
      )}

      {kind === "flight" && (
        <div className="form-grid">
          <div className="field"><label>From (airport codes)</label><input className="input" value={f.origins} onChange={set("origins")} placeholder="LHR, LGW, STN" />
            <span className="hint">Add nearby airports, comma-separated</span></div>
          <div className="field"><label>To</label><input className="input" required value={f.destinations} onChange={set("destinations")} placeholder="BCN" /></div>
          <div className="field"><label>Depart</label><input className="input" type="date" value={f.depart_date} onChange={set("depart_date")} /></div>
          <div className="field"><label>Return (optional)</label><input className="input" type="date" value={f.return_date} onChange={set("return_date")} /></div>
          <div className="field"><label>Flexible dates</label>
            <select className="select" value={f.flex_days} onChange={set("flex_days")}>
              {[0, 1, 2, 3].map((n) => <option key={n} value={n}>{n ? `± ${n} day${n > 1 ? "s" : ""}` : "Exact dates"}</option>)}
            </select></div>
          <div className="field"><label>Email me below</label><input className="input" type="number" min="1" value={f.max_price} onChange={set("max_price")} placeholder="e.g. 120" /></div>
          <div className="field"><label>Check every</label>
            <select className="select" value={f.check_every_hours} onChange={set("check_every_hours")}>
              {[3, 6, 12, 24].map((h) => <option key={h} value={h}>{h} hours</option>)}
            </select></div>
          <div className="field"><label>Name (optional)</label><input className="input" value={f.title} onChange={set("title")} placeholder="Summer in Barcelona" /></div>
          {!status?.flights && <div className="banner amber full"><span className="banner-body small">Flight prices need a <b>DUFFEL_ACCESS_TOKEN</b> on the server (a free test token works). You can create the watch now.</span></div>}
        </div>
      )}

      {kind === "rail" && (
        <div className="form-grid">
          <div className="field"><label>From</label><input className="input" required value={f.origin} onChange={set("origin")} placeholder="Manchester Piccadilly" /></div>
          <div className="field"><label>To</label><input className="input" required value={f.destination} onChange={set("destination")} placeholder="London Euston" /></div>
          <div className="field"><label>Travel date</label><input className="input" type="date" value={f.travel_date} onChange={set("travel_date")} /></div>
          <div className="field"><label>Railcard (optional)</label><input className="input" value={f.railcard} onChange={set("railcard")} placeholder="16-25" /></div>
          <div className="field full"><label>Calling points for split tickets (optional)</label>
            <input className="input" value={f.stations} onChange={set("stations")} placeholder="MAN, SPT, CRE, MKC, EUS" />
            <span className="hint">Station codes in order. Used for split-ticket savings when fares are imported.</span></div>
          <div className="full small soft">You'll get an email when cheap Advance fares are usually released (~12 weeks before), and one more nudge a week later.</div>
        </div>
      )}

      <div className="row" style={{ justifyContent: "flex-end", marginTop: 20 }}>
        <button className="btn btn-primary" disabled={busy}>{busy ? <span className="spinner" /> : <Plus size={16} />}Create watch</button>
      </div>
    </form>
  );
}

function SplitChecker({ status }) {
  const { toast } = useApp();
  const [stations, setStations] = useState("");
  const [railcard, setRailcard] = useState("");
  const [result, setResult] = useState(null);

  async function check(e) {
    e.preventDefault();
    try { setResult(await api("/travel/rail/split/", { method: "POST", body: { stations, railcard } })); }
    catch (err) { setResult(null); toast(err.message, "error"); }
  }

  return (
    <form className="card pad fade-in" onSubmit={check}>
      <div className="row" style={{ marginBottom: 6 }}><Scissors size={18} className="muted" /><div className="h2" style={{ fontSize: 24 }}>Split-ticket finder</div>
        <span className="spacer" /><span className={`chip ${status?.rail_fares ? "green" : ""}`}>{status?.rail_fares ? `${status.rail_fares.toLocaleString()} fares loaded` : "No fares imported"}</span></div>
      <p className="small soft" style={{ marginTop: 4 }}>
        In Great Britain, buying tickets for parts of a journey is often cheaper than one ticket, and it's legal if your train stops at the split stations.
      </p>
      <div className="row wrap" style={{ gap: 10 }}>
        <input className="input" style={{ flex: "1 1 280px" }} value={stations} onChange={(e) => setStations(e.target.value)} placeholder="MAN, SPT, CRE, MKC, EUS (in calling order)" />
        <input className="input" style={{ width: 140 }} value={railcard} onChange={(e) => setRailcard(e.target.value)} placeholder="Railcard" />
        <button className="btn btn-soft" disabled={!status?.rail_fares}>Find savings</button>
      </div>
      {result && (
        <div className="split-result fade-in">
          <div className="row wrap" style={{ gap: 8 }}>
            {result.legs.map((leg, i) => (
              <span key={i} className="row" style={{ gap: 8 }}>
                <span className="leg"><b>{leg.from}→{leg.to}</b><span>£{leg.price} · {leg.ticket}</span></span>
                {i < result.legs.length - 1 && <ArrowRight size={14} className="muted" />}
              </span>
            ))}
          </div>
          <div className="row" style={{ marginTop: 12, gap: 14 }}>
            <span className="countdown">£{result.total}</span>
            {result.through_price && <span className="small muted">vs £{result.through_price} for one ticket</span>}
            {Number(result.saving) > 0 && <span className="chip green">Save £{result.saving}</span>}
          </div>
        </div>
      )}
      {!status?.rail_fares && <p className="tiny muted" style={{ marginBottom: 0 }}>Import UK fares with <span className="mono">manage.py import_rail_fares fares.csv</span> (see README).</p>}
    </form>
  );
}

export default function Travel() {
  const { toast } = useApp();
  const [watches, setWatches] = useState(null);
  const [status, setStatus] = useState(null);
  const [showNew, setShowNew] = useState(false);

  const load = () => Promise.all([api("/watches/"), api("/travel/status/")]).then(([w, s]) => { setWatches(w); setStatus(s); });
  useEffect(() => { load().catch((e) => toast(e.message, "error")); }, []);

  const sorted = useMemo(() => (watches || []).slice().sort((a, b) => Number(b.active) - Number(a.active)), [watches]);

  async function toggle(w) {
    await api(`/watches/${w.id}/`, { method: "PATCH", body: { active: !w.active } });
    load();
  }
  async function remove(w) {
    if (!window.confirm(`Delete “${w.title}”?`)) return;
    await api(`/watches/${w.id}/`, { method: "DELETE" });
    load();
  }
  async function checkNow(w) {
    try { await api(`/watches/${w.id}/check/`, { method: "POST" }); load(); toast("Checked ✓"); }
    catch (e) { toast(e.message, "error"); }
  }

  return (
    <main className="page">
      <div className="section-head fade-in" style={{ marginTop: 12 }}>
        <div>
          <div className="eyebrow">Never miss the moment</div>
          <h1 className="display" style={{ fontSize: 52 }}>Travel & <em>alerts</em></h1>
          <p className="soft" style={{ margin: "8px 0 0", maxWidth: 560 }}>
            Get emailed the minute something opens, catch flight prices when they drop, and find cheaper UK train splits.
          </p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowNew((s) => !s)}><Plus size={16} />New watch</button>
      </div>

      {(showNew || (watches && !watches.length)) && <div style={{ marginBottom: 24 }}><NewWatch status={status} onCreated={() => { setShowNew(false); load(); }} /></div>}

      {!watches ? <div className="skeleton" style={{ height: 160 }} /> : sorted.length === 0 ? null : (
        <div className="grid-2">
          {sorted.map((w) => {
            const k = KINDS[w.kind];
            return (
              <div key={w.id} id={`watch-${w.id}`} className={`card flat watch-card fade-in ${w.active ? "" : "paused"}`}>
                <div className="row">
                  <div className="icon-box" style={{ width: 38, height: 38, borderRadius: 12, display: "grid", placeItems: "center", color: "#fff", background: k.color }}><k.icon size={18} /></div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="h3" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{w.title}</div>
                    <div className="tiny muted">{describe(w)}</div>
                  </div>
                  {!w.active && <span className="chip">Paused</span>}
                </div>
                {w.kind === "flight" && w.best_price && (
                  <div className="row" style={{ gap: 16, marginTop: 4 }}>
                    <div><div className="tiny muted">Best seen</div><div className="countdown">{w.currency} {Number(w.best_price).toFixed(0)}</div></div>
                    <Sparkline history={w.history} />
                  </div>
                )}
                {w.kind === "rail" && w.best_offer?.is_split && Number(w.best_offer.saving) > 0 && (
                  <span className="chip green">Split saves £{w.best_offer.saving}</span>
                )}
                <div className="small soft">{w.message}</div>
                <div className="row" style={{ marginTop: "auto" }}>
                  {w.next_check_at && w.active && <span className="tiny muted row" style={{ gap: 5 }}><AlarmClock size={12} />{w.kind === "flight" ? "Next check" : "Next alert"} {whenLabel(w.next_check_at)}</span>}
                  {!w.active && w.last_checked_at && <span className="tiny muted">Last run {relative(w.last_checked_at)}</span>}
                  <span className="spacer" />
                  {w.kind === "flight" && w.best_offer?.link && <a className="btn btn-ghost btn-icon btn-sm" href={w.best_offer.link} target="_blank" rel="noreferrer" title="See flights"><ExternalLink size={15} /></a>}
                  {w.kind === "release" && w.url && <a className="btn btn-ghost btn-icon btn-sm" href={w.url} target="_blank" rel="noreferrer" title="Open page"><ExternalLink size={15} /></a>}
                  {w.kind === "flight" && w.active && <button className="btn btn-ghost btn-icon btn-sm" onClick={() => checkNow(w)} title="Check now"><RefreshCw size={15} /></button>}
                  <button className="btn btn-ghost btn-icon btn-sm" onClick={() => toggle(w)} title={w.active ? "Pause" : "Resume"}>{w.active ? <Pause size={15} /> : <Play size={15} />}</button>
                  <button className="btn btn-ghost btn-icon btn-sm" onClick={() => remove(w)} title="Delete"><Trash2 size={15} /></button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <section className="section"><SplitChecker status={status} /></section>
      {watches && !watches.length && !showNew && <Empty icon={BellRing} title="No watches yet">Create one above.</Empty>}
    </main>
  );
}
