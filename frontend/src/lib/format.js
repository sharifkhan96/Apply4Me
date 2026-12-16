export function eventDate(iso) {
  if (!iso) return null;
  const d = new Date(iso);
  return {
    month: d.toLocaleString(undefined, { month: "short" }).toUpperCase(),
    day: d.getDate(),
    weekday: d.toLocaleString(undefined, { weekday: "long" }),
    time: d.toLocaleString(undefined, { hour: "numeric", minute: "2-digit" }),
    long: d.toLocaleString(undefined, { weekday: "long", month: "long", day: "numeric" }),
  };
}

export function relative(iso) {
  if (!iso) return "";
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 86400 * 7) return `${Math.floor(diff / 86400)}d ago`;
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function greeting() {
  const h = new Date().getHours();
  return h < 5 ? "Up late" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

export function hostOf(url) {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return url; }
}

// Deterministic gradient for events without a cover image.
const PALETTES = [
  ["#7c5cff", "#e0559b"], ["#ff9a5a", "#e0559b"], ["#2fb8a6", "#4f7cff"], ["#f5b83d", "#ff6a5a"],
  ["#4f7cff", "#9b6bff"], ["#e0559b", "#ffb86b"], ["#1fa97a", "#c3e85b"],
];
export function coverGradient(seed = "") {
  let h = 0;
  for (const c of String(seed)) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  const [a, b] = PALETTES[h % PALETTES.length];
  return `radial-gradient(120% 120% at 0% 0%, ${a} 0%, transparent 60%), radial-gradient(120% 120% at 100% 100%, ${b} 0%, transparent 60%), linear-gradient(135deg, ${a}, ${b})`;
}

// <input type="datetime-local"> wants "YYYY-MM-DDTHH:mm" in local time.
export function toLocalInput(date) {
  const d = new Date(date);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function whenLabel(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  const today = new Date();
  const tomorrow = new Date(); tomorrow.setDate(today.getDate() + 1);
  const time = d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
  if (d.toDateString() === today.toDateString()) return `Today, ${time}`;
  if (d.toDateString() === tomorrow.toDateString()) return `Tomorrow, ${time}`;
  return `${d.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}, ${time}`;
}

export function countdown(iso) {
  const ms = new Date(iso).getTime() - Date.now();
  if (ms <= 0) return "any moment now";
  const m = Math.round(ms / 60000);
  if (m < 60) return `in ${m} min`;
  const h = Math.floor(m / 60);
  if (h < 48) return `in ${h}h ${m % 60 ? `${m % 60}m` : ""}`.trim();
  return `in ${Math.floor(h / 24)} days`;
}

export function presetTimes() {
  const now = new Date();
  const inHour = new Date(now.getTime() + 60 * 60000);
  const tonight = new Date(now); tonight.setHours(20, 0, 0, 0);
  const tomorrow9 = new Date(now); tomorrow9.setDate(now.getDate() + 1); tomorrow9.setHours(9, 0, 0, 0);
  const monday = new Date(now); monday.setDate(now.getDate() + ((8 - now.getDay()) % 7 || 7)); monday.setHours(9, 0, 0, 0);
  const list = [["In 1 hour", inHour]];
  if (tonight > inHour) list.push(["Tonight 20:00", tonight]);
  list.push(["Tomorrow 09:00", tomorrow9], ["Monday 09:00", monday]);
  return list;
}
