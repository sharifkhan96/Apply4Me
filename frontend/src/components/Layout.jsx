import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router";
import { CalendarCheck, Check, LogOut, MessageSquareText, Moon, Plane, Settings, Sparkles, Sun, UserRound } from "lucide-react";
import { useApp } from "../lib/store";
import Assistant from "./Assistant";

export function Aurora() {
  return <div className="aurora" aria-hidden><span /><span /><span /></div>;
}

export function Brand() {
  return (
    <span className="brand">
      <span className="brand-mark"><Check size={17} strokeWidth={3.2} /></span>
      <span>Apply<em>4</em>Me</span>
    </span>
  );
}

export default function Layout() {
  const { profile, theme, toggleTheme, signOut } = useApp();
  const [scrolled, setScrolled] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const initials = ((profile?.first_name?.[0] || "") + (profile?.last_name?.[0] || "")).toUpperCase() || "·";
  const links = [
    { to: "/", label: "Apply", icon: Sparkles, end: true },
    { to: "/applications", label: "Events", icon: CalendarCheck },
    { to: "/travel", label: "Travel", icon: Plane },
    { to: "/profile", label: "Profile", icon: UserRound },
    { to: "/answers", label: "Answers", icon: MessageSquareText },
    { to: "/settings", label: "Settings", icon: Settings },
  ];

  const navLinks = links.map(({ to, label, icon: Icon, end }) => (
    <NavLink key={to} to={to} end={end}><Icon size={16} /><span>{label}</span></NavLink>
  ));

  return (
    <div className="shell">
      <Aurora />
      <header className={`topbar ${scrolled ? "scrolled" : ""}`}>
        <NavLink to="/"><Brand /></NavLink>
        <nav className="nav desktop-nav">{navLinks}</nav>
        <div className="topbar-right">
          <button className="btn btn-ghost btn-icon" onClick={toggleTheme} title="Toggle theme" aria-label="Toggle theme">
            {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
          </button>
          <button className="btn btn-ghost btn-icon" title="Sign out" aria-label="Sign out"
            onClick={async () => { await signOut(); navigate("/login"); }}>
            <LogOut size={17} />
          </button>
          <NavLink to="/profile" className="avatar" title="Your profile">{initials}</NavLink>
        </div>
      </header>
      <Outlet />
      <nav className="nav mobile-nav">{navLinks}</nav>
      <Assistant />
    </div>
  );
}
