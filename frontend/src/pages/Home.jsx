import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router";
import { AlarmClock, ArrowRight, CalendarHeart, Clock3, Rocket, Sparkles, Wand2 } from "lucide-react";
import { api } from "../lib/api";
import { useApp } from "../lib/store";
import { countdown, eventDate, greeting, hostOf, relative, whenLabel } from "../lib/format";
import CommandBar from "../components/CommandBar";
import { Cover, DateBadge, ProgressRing, StatusChip } from "../components/ui";

export default function Home() {
  const { profile } = useApp();
  const [stats, setStats] = useState(null);
  const [recent, setRecent] = useState([]);

  const load = useCallback(async () => {
    const [s, list] = await Promise.all([api("/stats/"), api("/applications/")]);
    setStats(s);
    setRecent(list.slice(0, 6));
  }, []);
  useEffect(() => { load().catch(() => {}); }, [load]);

  const attention = recent.filter((a) => ["needs_input", "ready", "failed", "needs_browser"].includes(a.status));
  const recentList = recent.filter((a) => !["scheduled", "running"].includes(a.status));

  return (
    <main className="page">
      <section className="hero fade-in">
        <div className="eyebrow">{greeting()}{profile?.first_name ? `, ${profile.first_name}` : ""}</div>
        <h1 className="display">Where are you <em>going</em> next?</h1>
        <p className="lead">Paste a link, type the event's name, or just say it. Apply4Me finds the form,
          fills it with your profile and applies for you.</p>
        <CommandBar onDone={load} />
      </section>

      {profile && profile.completeness < 70 && (
        <Link to="/profile" className="card pad fade-in row" style={{ marginTop: 40, gap: 18 }}>
          <ProgressRing value={profile.completeness} size={56} stroke={5} />
          <div style={{ flex: 1 }}>
            <div className="h3">Your profile is {profile.completeness}% complete</div>
            <div className="small soft">The more Apply4Me knows, the fewer questions it leaves for you. It takes about two minutes.</div>
          </div>
          <span className="btn btn-soft btn-sm">Finish profile <ArrowRight size={14} /></span>
        </Link>
      )}

      {stats?.scheduled?.length > 0 && (
        <section className="section fade-in">
          <div className="section-head">
            <div className="h2" style={{ fontSize: 26 }}>Scheduled</div>
            <span className="small muted">Applies by itself, then emails you</span>
          </div>
          <div className="grid-2">
            {stats.scheduled.map((a) => (
              <Link key={a.id} to={`/applications/${a.id}`} className="card flat mini-event" style={{ padding: 14 }}>
                <Cover app={a} size={48} />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="h3" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.event_title || hostOf(a.url)}</div>
                  <div className="tiny muted row" style={{ gap: 6 }}><AlarmClock size={12} />{whenLabel(a.scheduled_for)} · {countdown(a.scheduled_for)}</div>
                </div>
                {a.missing_count > 0 ? <span className="chip amber">{a.missing_count} to answer</span> : <span className="pulse-dot" />}
              </Link>
            ))}
          </div>
        </section>
      )}

      {stats && (
        <section className="section stats fade-in">
          <div className="card flat stat">
            <div className="label small soft"><Rocket size={15} />Applied</div>
            <div className="value">{stats.submitted}<small>events</small></div>
          </div>
          <div className="card flat stat">
            <div className="label small soft"><Clock3 size={15} />Time saved</div>
            <div className="value">{stats.minutes_saved}<small>min</small></div>
          </div>
          <div className="card flat stat">
            <div className="label small soft"><Wand2 size={15} />Fields autofilled</div>
            <div className="value">{stats.fields_autofilled}</div>
          </div>
          <div className="card flat stat">
            <div className="label small soft"><Sparkles size={15} />This month</div>
            <div className="value">{stats.this_month}<small>applied</small></div>
          </div>
        </section>
      )}

      <div className="grid-2 section" style={{ alignItems: "start", gap: 20 }}>
        <section>
          <div className="section-head">
            <div className="h2" style={{ fontSize: 26 }}>Coming up</div>
            <Link to="/applications" className="small muted">All events →</Link>
          </div>
          <div className="card flat" style={{ padding: 8 }}>
            {stats?.upcoming?.length ? stats.upcoming.map((a) => {
              const d = eventDate(a.event_start);
              return (
                <Link key={a.id} to={`/applications/${a.id}`} className="mini-event">
                  <DateBadge iso={a.event_start} />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="h3" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.event_title}</div>
                    <div className="tiny muted">{d.weekday} · {d.time}{a.event_location ? ` · ${a.event_location}` : ""}</div>
                  </div>
                </Link>
              );
            }) : (
              <div className="row" style={{ padding: 18, gap: 14 }}>
                <CalendarHeart size={22} className="muted" />
                <span className="small soft">Events you apply to show up here, with a one-tap calendar export.</span>
              </div>
            )}
          </div>
        </section>

        <section>
          <div className="section-head">
            <div className="h2" style={{ fontSize: 26 }}>{attention.length ? "Needs you" : "Recent"}</div>
            {stats?.needs_attention > 0 && <span className="chip amber">{stats.needs_attention} waiting</span>}
          </div>
          <div className="card flat" style={{ padding: 8 }}>
            {(attention.length ? attention : recentList).slice(0, 5).map((a) => (
              <Link key={a.id} to={`/applications/${a.id}`} className="mini-event">
                <Cover app={a} size={44} />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="h3" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.event_title || hostOf(a.url)}</div>
                  <div className="tiny muted">{hostOf(a.url)} · {relative(a.created_at)}</div>
                </div>
                <StatusChip status={a.status} />
              </Link>
            ))}
            {!recent.length && (
              <div className="row" style={{ padding: 18, gap: 14 }}>
                <Sparkles size={22} className="muted" />
                <span className="small soft">Nothing yet. Try the demo event above to see Apply4Me work.</span>
              </div>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}
