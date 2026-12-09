// Every call to the backend goes through here.
// Same server in production (FastAPI serves this app), Vite proxy in development.
const BASE = import.meta.env.VITE_API_BASE || "";

export const APP_NAME = "FixLanka"; // change the app name here
export const DEMO_LOCATION = { lat: 6.9271, lng: 79.8612 }; // keep in sync with app/seed.py

// ---- staff sign-in (citizens never log in) ----
const STAFF_KEY = "staff_session";
export function getStaff() {
  try { return JSON.parse(localStorage.getItem(STAFF_KEY) || "null"); } catch { return null; }
}
function setStaff(s) {
  try { if (s) localStorage.setItem(STAFF_KEY, JSON.stringify(s)); else localStorage.removeItem(STAFF_KEY); } catch { /* ignore */ }
  window.dispatchEvent(new Event("staff-change"));
}

async function request(path, { method = "GET", json, form } = {}) {
  const opts = { method, headers: {} };
  const staff = getStaff();
  if (staff?.token) opts.headers.Authorization = `Bearer ${staff.token}`;
  if (json !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(json);
  } else if (form) {
    opts.body = form;
  }
  const res = await fetch(BASE + path, opts);
  const text = await res.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!res.ok) {
    let msg = data && data.detail ? data.detail : `Request failed (${res.status})`;
    if (Array.isArray(msg)) msg = msg.map((d) => `${(d.loc || []).slice(-1)[0]}: ${d.msg}`).join("; ");
    const err = new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
    err.status = res.status;
    if (res.status === 401 && staff?.token && !path.startsWith("/api/auth/login")) setStaff(null); // session ended
    throw err;
  }
  return data;
}

export const media = (url) => (url && !url.startsWith("http") ? BASE + url : url);

// ---- anonymous identity (no account) ----
export function getToken() {
  try { return localStorage.getItem("reporter_token") || ""; } catch { return ""; }
}
export function setToken(t) {
  try { if (t) localStorage.setItem("reporter_token", t); } catch { /* private mode */ }
}

export const api = {
  // staff login
  login: async (username, password) => {
    const r = await request("/api/auth/login", { method: "POST", json: { username, password } });
    setStaff({ token: r.token, user: r.user });
    return r.user;
  },
  logout: async () => { try { await request("/api/auth/logout", { method: "POST" }); } finally { setStaff(null); } },
  demoAccounts: () => request("/api/auth/demo-accounts"),
  auditLog: () => request("/api/admin/audit"),
  integrityCase: (code) => request(`/api/admin/integrity/${code}`),
  health: () => request("/api/health"),
  stats: () => request("/api/stats"),
  allTickets: (status) => request(`/api/tickets${status ? `?status=${status}` : ""}`),
  // citizen
  report: ({ lat, lng, text, photos, audio }) => {
    const f = new FormData();
    f.append("lat", lat);
    f.append("lng", lng);
    f.append("text", text || "");
    (photos || []).forEach((p) => f.append("photos", p));
    if (audio) f.append("audio", audio, audio.type === "audio/wav" ? "voice.wav" : "voice.webm");
    if (getToken()) f.append("reporter_token", getToken());
    return request("/api/reports", { method: "POST", form: f });
  },
  ticket: (code) => request(`/api/tickets/${encodeURIComponent(code)}`),
  nearby: (lat, lng, radius = 2000, includeFixed = true) =>
    request(`/api/tickets/nearby?lat=${lat}&lng=${lng}&radius_m=${radius}&include_fixed=${includeFixed}`),
  metoo: (id) => request(`/api/tickets/${id}/metoo`, { method: "POST", json: { reporter_token: getToken() || null } }),
  reopen: (id, reason) => request(`/api/tickets/${id}/reopen`, { method: "POST", json: { reporter_token: getToken(), reason } }),
  myReports: () => request(`/api/my/reports?token=${encodeURIComponent(getToken())}`),
  follow: (body) => request("/api/subscriptions", { method: "POST", json: { token: getToken(), ...body } }),
  notifications: (unreadOnly = false) =>
    request(`/api/notifications?token=${encodeURIComponent(getToken())}&unread_only=${unreadOnly}`),
  // integrity
  integrityStart: ({ text, audio, anonymity, contact, location }) => {
    const f = new FormData();
    f.append("text", text || "");
    f.append("anonymity", anonymity);
    if (contact) f.append("contact", contact);
    if (location) { f.append("lat", location.lat); f.append("lng", location.lng); }
    if (audio) f.append("audio", audio, "voice.wav");
    return request("/api/integrity/start", { method: "POST", form: f });
  },
  integrityAnswer: (code, pin, { text, audio }) => {
    const f = new FormData();
    f.append("pin", pin);
    f.append("text", text || "");
    if (audio) f.append("audio", audio, "voice.wav");
    return request(`/api/integrity/${code}/answer`, { method: "POST", form: f });
  },
  integrityReply: (code, pin, text) => request(`/api/integrity/${code}/messages`, { method: "POST", json: { pin, text } }),
  integritySetStatus: (code, status, note) => request(`/api/admin/integrity/${code}/status`, { method: "POST", json: { status, note } }),
  integrityAsk: (code, text) => request(`/api/admin/integrity/${code}/messages`, { method: "POST", json: { text } }),
  integrityView: (code, pin) => request(`/api/integrity/${code}/view`, { method: "POST", json: { pin } }),
  integrityFinalize: (code, pin) => request(`/api/integrity/${code}/finalize`, { method: "POST", json: { pin } }),
  integritySubmit: (code, pin) => request(`/api/integrity/${code}/submit`, { method: "POST", json: { pin } }),
  integritySent: (code, pin) => request(`/api/integrity/${code}/mark-sent`, { method: "POST", json: { pin } }),
  // officer
  offices: () => request("/api/offices"),
  inbox: (officeId) => request(`/api/offices/${officeId}/tickets`),
  startWork: (id, officer) => request(`/api/tickets/${id}/status`, { method: "POST", json: { status: "in_progress", officer } }),
  submitFix: (id, { photo, lat, lng, officer, note }) => {
    const f = new FormData();
    f.append("photo", photo);
    if (lat != null) f.append("lat", lat);
    if (lng != null) f.append("lng", lng);
    f.append("officer", officer || "Officer");
    f.append("note", note || "");
    return request(`/api/tickets/${id}/fix`, { method: "POST", form: f });
  },
  setDeadline: (id, deadline, reason) => request(`/api/tickets/${id}/deadline`, { method: "POST", json: { deadline, reason } }),
  override: (id, body) => request(`/api/tickets/${id}`, { method: "PATCH", json: body }),
  // admin
  runEscalations: (useAgent) => request(`/api/admin/escalations/run?use_agent=${useAgent}`, { method: "POST" }),
  scoreboard: () => request("/api/admin/scoreboard"),
  makeOverdue: (id) => request(`/api/admin/demo/age/${id}`, { method: "POST" }),
  integrityCases: () => request("/api/admin/integrity"),
  integrityPatterns: () => request("/api/admin/integrity-patterns"),
  seedDemo: () => request("/api/admin/demo/seed", { method: "POST" }),
  resetDemo: () => request("/api/admin/demo/reset?confirm=DELETE", { method: "POST" }),
};
