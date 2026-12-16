import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { ArrowRight, Check, Mic } from "lucide-react";
import { api } from "../lib/api";
import { useApp } from "../lib/store";
import { Brand } from "../components/Layout";

export default function AuthPage({ mode }) {
  const isLogin = mode === "login";
  const { signIn, toast } = useApp();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "", first_name: "", last_name: "" });
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const body = isLogin ? { email: form.email, password: form.password } : form;
      const res = await api(isLogin ? "/auth/login/" : "/auth/register/", { method: "POST", body });
      signIn(res.token);
      navigate(isLogin ? "/" : "/profile");
      if (!isLogin) toast("Welcome! Fill in your profile once, and never again.");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth">
      <div className="auth-art">
        <div style={{ color: "#fff" }}><Brand /></div>
        <div>
          <h1 className="display">Stop typing your name<br />into <em>forms.</em></h1>
          <p style={{ fontSize: 18, opacity: 0.85, maxWidth: 440, marginTop: 18 }}>
            Tell Apply4Me which event, by link, by name or by voice. It fills the registration with your
            profile and applies for you.
          </p>
        </div>
        <div className="tiny" style={{ opacity: 0.7 }}>Google Forms · Microsoft Forms · Luma · Eventbrite · any web form</div>
        <div className="floating">
          <div className="card pad">
            <div className="row tiny" style={{ opacity: 0.85 }}><Mic size={14} /> “Apply for me to Founders Night”</div>
            <div className="divider" style={{ background: "rgba(255,255,255,.2)", margin: "14px 0" }} />
            {["First name", "Email", "University", "Year of study", "CV"].map((f) => (
              <div key={f} className="row small" style={{ margin: "7px 0" }}>
                <span style={{ width: 18, height: 18, borderRadius: 99, background: "#3dd68c", display: "grid", placeItems: "center" }}>
                  <Check size={11} strokeWidth={4} color="#0b3b26" />
                </span>{f}
              </div>
            ))}
            <div className="row small" style={{ marginTop: 14, fontWeight: 600 }}>Submitted for you</div>
          </div>
        </div>
      </div>

      <div className="auth-form">
        <form className="card fade-in" onSubmit={submit}>
          <div className="h2">{isLogin ? "Welcome back" : "Create your account"}</div>
          <p className="soft small" style={{ margin: "6px 0 22px" }}>
            {isLogin ? "Sign in to keep applying in seconds." : "One profile. Every event. Zero retyping."}
          </p>
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {!isLogin && (
              <div className="grid-2">
                <div className="field"><label>First name</label><input className="input" value={form.first_name} onChange={set("first_name")} autoComplete="given-name" /></div>
                <div className="field"><label>Last name</label><input className="input" value={form.last_name} onChange={set("last_name")} autoComplete="family-name" /></div>
              </div>
            )}
            <div className="field"><label>Email</label>
              <input className="input" type="email" required value={form.email} onChange={set("email")} autoComplete="email" /></div>
            <div className="field"><label>Password</label>
              <input className="input" type="password" required minLength={8} value={form.password} onChange={set("password")}
                autoComplete={isLogin ? "current-password" : "new-password"} /></div>
            <button className="btn btn-primary btn-lg btn-block" disabled={busy} style={{ marginTop: 6 }}>
              {busy ? <span className="spinner" /> : <>{isLogin ? "Sign in" : "Get started"}<ArrowRight size={17} /></>}
            </button>
          </div>
          <p className="small muted" style={{ textAlign: "center", marginTop: 20, marginBottom: 0 }}>
            {isLogin ? <>New here? <Link to="/register" style={{ color: "var(--accent)", fontWeight: 600 }}>Create an account</Link></>
              : <>Already have an account? <Link to="/login" style={{ color: "var(--accent)", fontWeight: 600 }}>Sign in</Link></>}
          </p>
        </form>
      </div>
    </div>
  );
}
