import { api } from "../api.js";
import { PAGE_ROLES } from "../staff.js";
import { Icon } from "../components/bits.jsx";

const ROLES = [
  { page: "officer", href: "#/officer", icon: "list", color: "var(--brand)", title: "Officer", who: "Council / RDA / NWSDB field officer",
    does: ["Review and prioritise assigned requests", "Submit repair evidence for verification", "Update category and assigned office"] },
  { page: "admin", href: "#/admin", icon: "chart", color: "var(--info)", title: "Admin & supervisor", who: "District secretariat / ministry",
    does: ["Service performance and department statistics", "Review and escalate overdue requests", "Manage demonstration data"] },
  { page: "investigator", href: "#/investigator", icon: "shield", color: "var(--violet)", title: "Investigator", who: "CIABOC · Police Commission · Narcotics",
    does: ["Anonymous bribery and drug reports", "Review hotspot and school proximity alerts", "Review repeated complaint references"] },
  { page: "city", href: "#/city", icon: "chart", color: "var(--ok)", title: "Public transparency", who: "Anyone, no login",
    does: ["Department response times", "Repair verification outcomes", "Public service request map"] },
];

// Separate public landing page; protected workspaces still enforce role permissions.
export default function Staff({ user }) {
  const can = (r) => !user || r.page === "city" || PAGE_ROLES[r.page].includes(user.role);
  return <div className="staff-landing stack">
    <section className="staff-hero"><div className="staff-hero-copy"><span className="staff-kicker"><Icon name="shield" size={17}/> FIXLANKA / STAFF SERVICES</span><h1>Staff portal</h1><p>Access departmental service requests, case management and performance reporting.</p><div className="staff-hero-actions">{user ? <><a className="btn primary" href={`#/${user.role}`}>Open my workspace <Icon name="arrow" size={16}/></a><button className="btn ghost" onClick={() => api.logout()}>Sign out</button></> : <a className="btn primary" href="#/login"><Icon name="lock" size={17}/> Staff sign in <Icon name="arrow" size={16}/></a>}<a className="staff-back" href="#/">Return to citizen app</a></div></div><aside className="staff-hero-note"><Icon name="shield" size={27}/><strong>{user ? `Welcome, ${user.name}` : "Role-based access"}</strong><span>{user ? `${user.role} · ${user.office || user.agency_name || user.username}` : "Use your staff account to access assigned requests and records."}</span></aside></section>
    <div className="staff-section-heading"><div><span className="eyebrow">Staff services</span><h2>Service directory</h2></div><span className="staff-section-note">{user ? "Your account permissions apply" : "Access depends on your assigned role"}</span></div>
    <div className="role-grid">{ROLES.map(r => {const ok=can(r); return <a key={r.href} className={`role-card ${ok ? "" : "locked"}`} href={ok ? r.href : undefined} style={{"--rc":r.color}} aria-disabled={!ok}><span className="role-ic"><Icon name={ok ? r.icon : "lock"} size={26}/></span><strong>{r.title}</strong><span className="muted small">{r.who}</span><ul>{r.does.map(d=><li key={d}>{d}</li>)}</ul><span className="role-go">{ok ? <>{!user && r.page!=="city" ? "Sign in to access" : "Open workspace"} <Icon name="arrow" size={16}/></> : "Restricted access"}</span></a>})}</div>
    <section className="staff-guidance"><div><Icon name="lock" size={22}/><div><strong>Staff access</strong><p>Staff access is limited to assigned roles and departments. Operational actions are audited by the live service.</p></div></div><div><Icon name="chart" size={22}/><div><strong>Public reporting</strong><p>Explore service performance without signing in. <a href="#/city">View public transparency →</a></p></div></div></section>
    <footer className="staff-footer"><span>FixLanka · Citizen services & staff operations</span><a href="#/about">About FixLanka</a><a href="#/">Citizen app</a></footer>
  </div>;
}
