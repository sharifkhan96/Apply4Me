import { useEffect, useRef, useState } from "react";
import { Bookmark, Calendar, Cpu, KeyRound, Moon, Zap } from "lucide-react";
import { api, API_URL, download } from "../lib/api";
import { useApp } from "../lib/store";

export default function Settings() {
  const { profile, setProfile, toast, theme, toggleTheme } = useApp();
  const [stats, setStats] = useState(null);
  const linkRef = useRef(null);

  useEffect(() => { api("/stats/").then(setStats).catch(() => {}); }, []);

  // React refuses javascript: URLs in JSX, so the bookmarklet's href is set directly on the element.
  useEffect(() => {
    if (!linkRef.current || !profile?.autofill_key) return;
    const src = `${API_URL}/api/autofill/bookmarklet.js?k=${encodeURIComponent(profile.autofill_key)}`;
    const code = `javascript:(function(){var s=document.createElement('script');s.src='${src}&t='+Date.now();document.body.appendChild(s);})();`;
    linkRef.current.setAttribute("href", code);
  }, [profile?.autofill_key]);

  if (!profile) return null;

  async function toggleAuto() {
    const res = await api("/profile/", { method: "PATCH", body: { auto_submit: !profile.auto_submit } });
    setProfile(res);
    toast(res.auto_submit ? "Auto-submit on: complete forms are sent right away." : "Auto-submit off: you'll review before sending.");
  }

  async function rotate() {
    if (!window.confirm("Make a new bookmarklet? The old one will stop working.")) return;
    await api("/profile/autofill-key/rotate/", { method: "POST" });
    const p = await api("/profile/");
    setProfile(p);
    toast("New key created. Drag the new bookmarklet to your bookmarks bar.");
  }

  return (
    <main className="page narrow">
      <div className="fade-in" style={{ margin: "12px 0 28px" }}>
        <div className="eyebrow">Preferences</div>
        <h1 className="display" style={{ fontSize: 52 }}>Settings</h1>
      </div>

      <section className="card pad fade-in">
        <div className="setting">
          <Zap size={20} className="muted" />
          <div className="text"><div className="h3">Auto-submit</div>
            <div className="small soft">When every required question is answered, apply immediately without a review step.</div></div>
          <label className="switch"><input type="checkbox" checked={profile.auto_submit} onChange={toggleAuto} /><span /></label>
        </div>
        <div className="setting">
          <Moon size={20} className="muted" />
          <div className="text"><div className="h3">Dark mode</div><div className="small soft">Easy on the eyes after the event.</div></div>
          <label className="switch"><input type="checkbox" checked={theme === "dark"} onChange={toggleTheme} /><span /></label>
        </div>
        <div className="setting">
          <Cpu size={20} className="muted" />
          <div className="text"><div className="h3">Browser engine</div>
            <div className="small soft">A headless Chrome that opens JavaScript-heavy sites (Microsoft Forms, Luma, Tally…) and applies like a person would.</div></div>
          {stats && <span className={`chip ${stats.browser_engine ? "green" : "amber"}`}><span className="dot" />{stats.browser_engine ? "Ready" : "Off"}</span>}
        </div>
        <div className="setting">
          <Calendar size={20} className="muted" />
          <div className="text"><div className="h3">Calendar export</div><div className="small soft">Every event you applied to, with a reminder 2 hours before.</div></div>
          <button className="btn btn-soft btn-sm" onClick={() => download("/applications/calendar/", "apply4me-events.ics")}>Download .ics</button>
        </div>
      </section>

      <section className="card pad section fade-in">
        <div className="row" style={{ marginBottom: 6 }}><Bookmark size={20} className="muted" /><div className="h2" style={{ fontSize: 26 }}>Autofill anywhere</div></div>
        <p className="soft small" style={{ marginTop: 4 }}>
          Some sites need you to be signed in, or show a CAPTCHA. For those, drag this button to your bookmarks bar.
          On any registration form, click it: Apply4Me fills every field it knows right in your browser, highlights what needs you,
          and you press submit yourself.
        </p>
        <div className="row wrap" style={{ margin: "20px 0 10px", gap: 16 }}>
          <a ref={linkRef} className="bookmarklet" onClick={(e) => { e.preventDefault(); toast("Drag me to your bookmarks bar ↑"); }}>
            <Zap size={16} />Apply4Me Autofill
          </a>
          <span className="small muted">← drag to your bookmarks bar</span>
        </div>
        <div className="row tiny muted" style={{ gap: 8, marginTop: 16 }}>
          <span className="chip" style={{ background: "rgba(48,164,108,.15)", color: "#30a46c" }}>filled</span>
          <span className="chip amber">needs you</span>
          <span className="chip blue">attach CV</span>
        </div>
        <hr className="divider" />
        <div className="row">
          <KeyRound size={16} className="muted" />
          <span className="small soft" style={{ flex: 1 }}>The bookmarklet carries a private key that can only read your profile for autofill. Lost a laptop? Rotate it.</span>
          <button className="btn btn-soft btn-sm" onClick={rotate}>Rotate key</button>
        </div>
      </section>

      <footer className="about fade-in">
        <div className="brand-mark" style={{ width: 26, height: 26, borderRadius: 8 }}>✓</div>
        <div className="small soft">
          Apply4Me is built by <b style={{ color: "var(--ink)" }}>Sharif Danish</b>. Ideas, bugs or event sites that don't work?{" "}
          <a href="mailto:Sharifdanish75@outlook.com?subject=Apply4Me%20feedback" style={{ color: "var(--accent)", fontWeight: 600 }}>Sharifdanish75@outlook.com</a>
        </div>
      </footer>
    </main>
  );
}
