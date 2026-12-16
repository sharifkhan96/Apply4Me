import { useEffect, useMemo, useState } from "react";
import { CalendarCheck, Download, Search } from "lucide-react";
import { api, download } from "../lib/api";
import { useApp } from "../lib/store";
import { EventCard, Empty } from "../components/ui";

const FILTERS = [
  ["", "All"], ["scheduled", "Scheduled"], ["submitted", "Submitted"], ["needs_input", "Needs you"], ["failed", "Failed"], ["needs_browser", "Browser"],
];

function groupKey(app) {
  const iso = app.event_start || app.created_at;
  const d = new Date(iso);
  return {
    key: d.toDateString(),
    title: d.toLocaleDateString(undefined, { month: "short", day: "numeric" }),
    sub: app.event_start ? d.toLocaleDateString(undefined, { weekday: "long" }) : "Applied",
    sort: d.getTime(),
  };
}

export default function Applications() {
  const { toast } = useApp();
  const [apps, setApps] = useState(null);
  const [filter, setFilter] = useState("");
  const [when, setWhen] = useState("upcoming");
  const [q, setQ] = useState("");

  useEffect(() => {
    const params = new URLSearchParams();
    if (filter) params.set("status", filter);
    if (q) params.set("q", q);
    const t = setTimeout(() => api(`/applications/?${params}`).then(setApps).catch((e) => toast(e.message, "error")), 200);
    return () => clearTimeout(t);
  }, [filter, q, toast]);

  const groups = useMemo(() => {
    if (!apps) return [];
    const now = Date.now() - 6 * 3600e3;
    const list = apps.filter((a) => {
      if (when === "all") return true;
      const t = a.event_start ? new Date(a.event_start).getTime() : null;
      return when === "upcoming" ? t === null || t >= now : t !== null && t < now;
    });
    const map = new Map();
    for (const a of list) {
      const g = groupKey(a);
      if (!map.has(g.key)) map.set(g.key, { ...g, items: [] });
      map.get(g.key).items.push(a);
    }
    const arr = [...map.values()];
    arr.sort((a, b) => (when === "past" ? b.sort - a.sort : a.sort - b.sort));
    return arr;
  }, [apps, when]);

  return (
    <main className="page">
      <div className="section-head fade-in" style={{ marginTop: 12 }}>
        <div>
          <div className="eyebrow">Your events</div>
          <h1 className="display" style={{ fontSize: 52 }}>Events</h1>
        </div>
        <div className="row wrap">
          <div className="tabs">
            {[["upcoming", "Upcoming"], ["past", "Past"], ["all", "All"]].map(([k, l]) => (
              <button key={k} className={when === k ? "on" : ""} onClick={() => setWhen(k)}>{l}</button>
            ))}
          </div>
          <button className="btn btn-soft btn-sm" onClick={() => download("/applications/calendar/", "apply4me-events.ics")
            .catch((e) => toast(e.message, "error"))}>
            <Download size={14} />Calendar
          </button>
        </div>
      </div>

      <div className="row wrap" style={{ marginBottom: 28, gap: 12 }}>
        <div style={{ position: "relative", flex: "1 1 260px" }}>
          <Search size={16} style={{ position: "absolute", left: 14, top: 14, color: "var(--ink-3)" }} />
          <input className="input" style={{ paddingLeft: 40, borderRadius: 99 }} placeholder="Search events, sites, places…"
            value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <div className="tabs">
          {FILTERS.map(([k, l]) => <button key={k} className={filter === k ? "on" : ""} onClick={() => setFilter(k)}>{l}</button>)}
        </div>
      </div>

      {!apps ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {[0, 1, 2].map((i) => <div key={i} className="skeleton" style={{ height: 136 }} />)}
        </div>
      ) : groups.length === 0 ? (
        <Empty icon={CalendarCheck} title={when === "past" ? "No past events yet" : "Nothing here yet"}>
          Go to <b>Apply</b> and paste a link, or say “apply for me to …”.
        </Empty>
      ) : (
        <div className="timeline">
          {groups.map((g) => (
            <div key={g.key} className="tl-group">
              <div className="tl-date"><b>{g.title}</b><span>{g.sub}</span></div>
              <div className="tl-items">{g.items.map((a) => <EventCard key={a.id} app={a} />)}</div>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}
