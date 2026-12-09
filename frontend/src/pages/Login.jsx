import { useEffect, useState } from "react";
import { api } from "../api.js";
import { go } from "../router.js";
import { HOME_FOR } from "../staff.js";
import { ErrorBox, Icon } from "../components/bits.jsx";

const ROLE_INFO = {
  officer: { icon: "list", color: "var(--brand)", label: "Officers", hint: "Sees only their own office's tickets" },
  admin: { icon: "chart", color: "var(--info)", label: "Admin", hint: "Dashboards, escalations, audit log" },
  investigator: { icon: "shield", color: "var(--violet)", label: "Investigators", hint: "Only their own agency's anonymous cases" },
};

// Staff sign-in. `next` = the page they were trying to open.
export default function Login({ next }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [demo, setDemo] = useState(null);

  useEffect(() => { api.demoAccounts().then(setDemo).catch(() => setDemo({ accounts: [] })); }, []);

  const signIn = async (u = username, p = password) => {
    setBusy(true); setError(null);
    try {
      const user = await api.login(u, p);
      go(`/${next && next !== "staff" && next !== "login" ? next : HOME_FOR[user.role]}`);
    } catch (e) { setError(e); } finally { setBusy(false); }
  };

  const groups = ["officer", "admin", "investigator"].map((r) => [r, (demo?.accounts || []).filter((a) => a.role === r)]);

  return (
    <div className="login-wrap">
      <section className="panel login-card">
        <div className="login-lock"><Icon name="lock" size={30} /></div>
        <span className="eyebrow">Staff services</span>
        <h1>Staff sign in</h1>
        <p className="muted small">Only authorised staff. Officers see their own office, investigators see their own agency. Every case opened is logged.</p>
        <form className="stack" onSubmit={(e) => { e.preventDefault(); signIn(); }}>
          <label>Username<input autoComplete="username" placeholder="Enter username" value={username} onChange={(e) => setUsername(e.target.value)} /></label>
          <label>Password<input autoComplete="current-password" type="password" placeholder="Enter password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
          <ErrorBox error={error} />
          <button className="btn primary big wide" disabled={busy || !username || !password}>{busy ? "Signing in…" : "Sign in"}</button>
        </form>
        <p className="hint">5 wrong passwords lock the account for 15 minutes. Citizens never need an account.</p>
      </section>

      {demo?.accounts?.length > 0 && (
        <section className="panel demo-accounts">
          <div className="row between wrap gap">
            <h2>Demo access <span className="muted xs">(preview only)</span></h2>
            <span className="chip mono">password: {demo.password}</span>
          </div>
          <p className="muted small">Tap one to sign in. Each department has its own account, so you can see that an officer can't open another office's tickets.</p>
          {groups.map(([role, list]) => list.length > 0 && (
            <div key={role} className="demo-group">
              <h3 style={{ color: ROLE_INFO[role].color }}><Icon name={ROLE_INFO[role].icon} size={16} /> {ROLE_INFO[role].label} <span className="muted xs">· {ROLE_INFO[role].hint}</span></h3>
              <div className="demo-grid">
                {list.map((a) => (
                  <button key={a.username} className="demo-acc" style={{ "--rc": ROLE_INFO[role].color }} disabled={busy}
                    onClick={() => { setUsername(a.username); setPassword(demo.password); signIn(a.username, demo.password); }}>
                    <span className="mono">{a.username}</span>
                    <small>{a.office || a.agency_name || a.name}</small>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}
