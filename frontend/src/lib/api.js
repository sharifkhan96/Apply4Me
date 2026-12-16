export const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8020").replace(/\/$/, "");
const TOKEN_KEY = "apply4me.token";

export const auth = {
  get token() { return localStorage.getItem(TOKEN_KEY); },
  set(token) { token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY); },
};

export class ApiError extends Error {
  constructor(message, status, data) { super(message); this.status = status; this.data = data; }
}

function firstError(data) {
  if (!data) return null;
  if (typeof data === "string") return data;
  if (data.detail) return data.detail;
  const [key, value] = Object.entries(data)[0] || [];
  if (!key) return null;
  const msg = Array.isArray(value) ? value[0] : typeof value === "string" ? value : JSON.stringify(value);
  return key === "non_field_errors" ? msg : `${key.replace(/_/g, " ")}: ${msg}`;
}

export async function api(path, { method = "GET", body, form, raw } = {}) {
  const headers = {};
  if (auth.token) headers.Authorization = `Token ${auth.token}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }

  let res;
  try {
    res = await fetch(`${API_URL}/api${path}`, { method, headers, body: payload });
  } catch {
    throw new ApiError("Can't reach the Apply4Me server. Is the backend running?", 0);
  }
  if (res.status === 401 && auth.token) {
    auth.set(null);
    window.dispatchEvent(new Event("apply4me:logout"));
  }
  if (raw) {
    if (!res.ok) throw new ApiError(`Request failed (${res.status})`, res.status);
    return res;
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(firstError(data) || `Request failed (${res.status})`, res.status, data);
  return data;
}

export async function download(path, filename) {
  const res = await api(path, { raw: true });
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: filename });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
