import { Icon } from "../components/bits.jsx";

const ROLES = [
  { href: "#/officer", icon: "list", color: "var(--brand)", title: "Officer", who: "Council / RDA / NWSDB field officer",
    does: ["Work queue sorted by AI priority", "Upload the after photo → AI verifies the fix", "Correct the AI's category or office"] },
  { href: "#/admin", icon: "chart", color: "var(--info)", title: "Admin & supervisor", who: "District secretariat / ministry",
    does: ["City KPIs and office leaderboard", "Escalate overdue tickets (Google ADK agent)", "Load or reset demo data"] },
  { href: "#/investigator", icon: "shield", color: "var(--violet)", title: "Investigator", who: "CIABOC · Police Commission · Narcotics",
    does: ["Anonymous bribery and drug reports", "AI drug hotspot map, alerts near schools", "Badge numbers named in several complaints"] },
  { href: "#/city", icon: "spark", color: "var(--ok)", title: "Public transparency", who: "Anyone, no login",
    does: ["How fast each office fixes problems", "Fake fixes caught by AI", "Every problem on one map"] },
];

// One place to reach every staff screen. Demo build: no login.
export default function Staff() {
  return (
    <div className="stack">
      <div>
        <span className="eyebrow">🔐 Staff portal</span>
        <h1>Who are you working as?</h1>
        <p className="muted small">Demo build: no login. In a real deployment each role signs in with a government account and sees only its own office.</p>
      </div>
      <div className="role-grid">
        {ROLES.map((r) => (
          <a key={r.href} className="role-card" href={r.href} style={{ "--rc": r.color }}>
            <span className="role-ic"><Icon name={r.icon} size={26} /></span>
            <strong>{r.title}</strong>
            <span className="muted small">{r.who}</span>
            <ul>{r.does.map((d) => <li key={d}>{d}</li>)}</ul>
            <span className="role-go">Open <Icon name="arrow" size={16} /></span>
          </a>
        ))}
      </div>
      <p className="hint">Tip for the demo: open the citizen app on your phone and this portal on the laptop, side by side.</p>
    </div>
  );
}
