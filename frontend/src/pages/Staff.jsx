import { api } from "../api.js";
import { PAGE_ROLES } from "../staff.js";
import { Icon } from "../components/bits.jsx";

const ROLES = [
  { page: "officer", href: "#/officer", icon: "list", color: "var(--brand)", title: "Officer", who: "Council / RDA / NWSDB field officer",
    does: ["Work queue sorted by AI priority", "Upload the after photo → AI verifies the fix", "Correct the AI's category or office"] },
  { page: "admin", href: "#/admin", icon: "chart", color: "var(--info)", title: "Admin & supervisor", who: "District secretariat / ministry",
    does: ["City KPIs and office leaderboard", "Escalate overdue tickets (Google ADK agent)", "Load or reset demo data"] },
  { page: "investigator", href: "#/investigator", icon: "shield", color: "var(--violet)", title: "Investigator", who: "CIABOC · Police Commission · Narcotics",
    does: ["Anonymous bribery and drug reports", "AI drug hotspot map, alerts near schools", "Badge numbers named in several complaints"] },
  { page: "city", href: "#/city", icon: "spark", color: "var(--ok)", title: "Public transparency", who: "Anyone, no login",
    does: ["How fast each office fixes problems", "Fake fixes caught by AI", "Every problem on one map"] },
];

// Signed-in landing page: what this account can open (others shown locked).
export default function Staff({ user }) {
  const can = (r) => r.page === "city" || PAGE_ROLES[r.page].includes(user.role);
  return (
    <div className="stack">
      <div className="row between wrap gap">
        <div>
          <span className="eyebrow">🔐 Staff portal</span>
          <h1>Welcome, {user.name}</h1>
          <p className="muted small">Signed in as <b className="mono">{user.username}</b> · {user.role}{user.office ? ` · ${user.office}` : ""}{user.agency_name ? ` · ${user.agency_name}` : ""}</p>
        </div>
        <button className="btn ghost" onClick={() => api.logout()}>Sign out</button>
      </div>
      <div className="role-grid">
        {ROLES.map((r) => {
          const ok = can(r);
          return (
            <a key={r.href} className={`role-card ${ok ? "" : "locked"}`} href={ok ? r.href : undefined} style={{ "--rc": r.color }} aria-disabled={!ok}>
              <span className="role-ic"><Icon name={ok ? r.icon : "lock"} size={26} /></span>
              <strong>{r.title}</strong>
              <span className="muted small">{r.who}</span>
              <ul>{r.does.map((d) => <li key={d}>{d}</li>)}</ul>
              <span className="role-go">{ok ? <>Open <Icon name="arrow" size={16} /></> : "🔒 Not for your account"}</span>
            </a>
          );
        })}
      </div>
      <p className="hint">Every sign-in, fix and opened anonymous case is written to the audit log (Admin → Audit log).</p>
    </div>
  );
}
