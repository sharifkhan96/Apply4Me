import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, auth } from "./api";

const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);

export function AppProvider({ children }) {
  const [token, setToken] = useState(auth.token);
  const [profile, setProfile] = useState(null);
  const [toasts, setToasts] = useState([]);
  const [theme, setTheme] = useState(() => localStorage.getItem("apply4me.theme") ||
    (window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light"));

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("apply4me.theme", theme);
  }, [theme]);

  const toast = useCallback((message, tone = "default") => {
    const id = Math.random().toString(36).slice(2);
    setToasts((t) => [...t, { id, message, tone }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3800);
  }, []);

  const refreshProfile = useCallback(async () => {
    if (!auth.token) return null;
    const p = await api("/profile/");
    setProfile(p);
    return p;
  }, []);

  const signIn = useCallback((newToken) => { auth.set(newToken); setToken(newToken); }, []);
  const signOut = useCallback(async () => {
    try { await api("/auth/logout/", { method: "POST" }); } catch { /* already gone */ }
    auth.set(null); setToken(null); setProfile(null);
  }, []);

  useEffect(() => {
    const onLogout = () => { setToken(null); setProfile(null); };
    window.addEventListener("apply4me:logout", onLogout);
    return () => window.removeEventListener("apply4me:logout", onLogout);
  }, []);

  useEffect(() => { if (token) refreshProfile().catch(() => {}); }, [token, refreshProfile]);

  const value = useMemo(() => ({
    token, profile, setProfile, refreshProfile, signIn, signOut, toast, theme,
    toggleTheme: () => setTheme((t) => (t === "dark" ? "light" : "dark")),
  }), [token, profile, refreshProfile, signIn, signOut, toast, theme]);

  return (
    <AppContext.Provider value={value}>
      {children}
      <div className="toast-host">
        {toasts.map((t) => <div key={t.id} className={`toast ${t.tone}`}>{t.message}</div>)}
      </div>
    </AppContext.Provider>
  );
}
