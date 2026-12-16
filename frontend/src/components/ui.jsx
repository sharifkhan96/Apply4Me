import { CalendarDays, Globe, MapPin } from "lucide-react";
import { Link } from "react-router";
import { coverGradient, eventDate, hostOf } from "../lib/format";

const STATUS = {
  submitted: { tone: "green", label: "Submitted" },
  ready: { tone: "violet", label: "Ready to send" },
  needs_input: { tone: "amber", label: "Needs you" },
  failed: { tone: "red", label: "Failed" },
  needs_browser: { tone: "blue", label: "Open in browser" },
  autofilled: { tone: "blue", label: "Autofilled" },
  scheduled: { tone: "violet", label: "Scheduled" },
  running: { tone: "blue", label: "Applying…" },
  cancelled: { tone: "", label: "Cancelled" },
};

export function StatusChip({ status }) {
  const s = STATUS[status] || { tone: "", label: status };
  return <span className={`chip ${s.tone}`}><span className="dot" />{s.label}</span>;
}

export function Cover({ app, size }) {
  const style = size ? { width: size, height: size } : undefined;
  if (app.event_image) {
    return <div className="cover" style={style}><img src={app.event_image} alt="" loading="lazy"
      onError={(e) => { e.currentTarget.parentElement.style.background = coverGradient(app.url); e.currentTarget.remove(); }} /></div>;
  }
  const letter = (app.event_title || hostOf(app.url) || "?").trim()[0]?.toUpperCase();
  return (
    <div className="cover" style={{ ...style, background: coverGradient(app.url) }}>
      <span className="cover-letter">{letter}</span>
    </div>
  );
}

export function EventCard({ app }) {
  const d = eventDate(app.event_start);
  return (
    <Link to={`/applications/${app.id}`} className="card flat event-card fade-in">
      <div className="body">
        <div className="row small muted">
          {d ? <span>{d.time}</span> : <span>{hostOf(app.url)}</span>}
          <span className="spacer" />
          <StatusChip status={app.status} />
        </div>
        <div className="title">{app.event_title || hostOf(app.url)}</div>
        {app.event_location && <div className="meta"><MapPin size={14} /><span>{app.event_location}</span></div>}
        <div className="meta"><Globe size={14} /><span>{app.platform_label} · {hostOf(app.url)}</span></div>
        {d && <div className="meta"><CalendarDays size={14} /><span>{d.long}</span></div>}
      </div>
      <Cover app={app} />
    </Link>
  );
}

export function DateBadge({ iso }) {
  const d = eventDate(iso);
  if (!d) return null;
  return <div className="date-badge"><div className="m">{d.month}</div><div className="d">{d.day}</div></div>;
}

export function ProgressRing({ value, size = 64, stroke = 6 }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return (
    <div className="ring-wrap" style={{ width: size, height: size }}>
      <svg width={size} height={size}>
        <defs>
          <linearGradient id="ring-g" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#7c5cff" /><stop offset=".6" stopColor="#e0559b" /><stop offset="1" stopColor="#ff9a5a" />
          </linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--line-strong)" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="url(#ring-g)" strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - (value || 0) / 100)} style={{ transition: "stroke-dashoffset 1s var(--ease)" }} />
      </svg>
      <div className="ring-val">{value ?? 0}%</div>
    </div>
  );
}

export function Empty({ icon: Icon, title, children }) {
  return (
    <div className="card empty fade-in">
      <div className="empty-art"><Icon size={30} /></div>
      <div className="h2" style={{ fontSize: 28 }}>{title}</div>
      <div className="soft" style={{ marginTop: 8 }}>{children}</div>
    </div>
  );
}
