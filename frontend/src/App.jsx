import { useEffect, useState } from "react";
import { APP_NAME, api, getToken } from "./api.js";
import { LANGS, LangContext, useT } from "./i18n.js";
import { Icon, Logo } from "./components/bits.jsx";
import Home from "./pages/Home.jsx";
import Report from "./pages/Report.jsx";
import Ticket from "./pages/Ticket.jsx";
import Nearby from "./pages/Nearby.jsx";
import Activity from "./pages/Activity.jsx";
import Integrity from "./pages/Integrity.jsx";
import Investigator from "./pages/Investigator.jsx";
import Staff from "./pages/Staff.jsx";
import Login from "./pages/Login.jsx";
import About from "./pages/About.jsx";
import { Drawer, MenuBar, ThemeToggle } from "./components/Menu.jsx";
import { PAGE_ROLES, useStaff } from "./staff.js";
import Officer from "./pages/Officer.jsx";
import Admin from "./pages/Admin.jsx";
import { go } from "./router.js";

// Tiny hash router: #/report, #/ticket/LK-ABCDE, #/officer ...
function useRoute() {
  const read = () => (window.location.hash.replace(/^#/, "") || "/").split("/").filter(Boolean);
  const [parts, setParts] = useState(read);
  useEffect(() => {
    const on = () => { setParts(read()); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return parts;
}

function Toasts({ items, onClose }) {
  return (
    <div className="toasts">
      {items.map((n) => (
        <div key={n.id} className="toast" onClick={() => { onClose(n.id); go(n.ticket_id ? "/activity" : "/activity"); }}>
          <span className="toast-ic">🔔</span>
          <div><strong>{n.title}</strong><span>{n.body}</span></div>
        </div>
      ))}
    </div>
  );
}

function TabBar({ route, unread }) {
  const t = useT();
  const r = route[0] || "";
  const tab = (path, icon, key, extra) => (
    <a href={`#/${path}`} className={`tab ${r === path ? "on" : ""}`}>
      <span className="tab-ic"><Icon name={icon} size={22} />{extra}</span>
      <span>{t(key)}</span>
    </a>
  );
  return (
    <nav className="tabbar">
      {tab("", "home", "tabHome")}
      {tab("nearby", "map", "tabMap")}
      <a href="#/report" className="fab" aria-label={t("tabReport")}><Icon name="plus" size={30} stroke={2.6} /></a>
      {tab("activity", "bell", "tabActivity", unread > 0 && <em className="badge">{unread}</em>)}
      {tab("integrity", "shield", "tabSafe")}
    </nav>
  );
}

function StaffNav({ route, user }) {
  const item = (path, icon, label) => (!user || PAGE_ROLES[path].includes(user.role)) && (
    <a href={`#/${path}`} className={route[0] === path ? "on" : ""}><Icon name={icon} size={18} /> {label}</a>
  );
  return (
    <nav className="staffnav">
      {item("staff", "home", "Staff portal")}
      {!user && <a href="#/login"><Icon name="lock" size={18} /> Sign in</a>}
      {user && item("officer", "list", "Officer")}
      {user && item("admin", "chart", "Admin")}
      {user && item("investigator", "shield", "Investigator")}
      {user && (
        <span className="who" title={user.office || user.agency_name || ""}>
          <b>{user.username}</b>
          <button className="link" onClick={() => api.logout().then(() => go("/staff"))}>Sign out</button>
        </span>
      )}
      <a href="#/">← Citizen app</a>
    </nav>
  );
}

function NoAccess({ user }) {
  return (
    <div className="panel center" style={{ maxWidth: 520, margin: "40px auto" }}>
      <span style={{ fontSize: "2.4rem" }}>🚫</span>
      <h2>Your account can't open this page</h2>
      <p className="muted">Signed in as <b>{user.username}</b> ({user.role}{user.office ? `, ${user.office}` : ""}{user.agency_name ? `, ${user.agency_name}` : ""}).</p>
      <div className="row gap" style={{ justifyContent: "center" }}>
        <a className="btn ghost" href="#/staff">Back to portal</a>
        <button className="btn primary" onClick={() => api.logout().then(() => go("/staff"))}>Sign in as someone else</button>
      </div>
    </div>
  );
}

export default function App() {
  const route = useRoute();
  const [lang, setLangState] = useState(() => {
    try { return localStorage.getItem("lang") || "si"; } catch { return "si"; }
  });
  const setLang = (l) => { setLangState(l); try { localStorage.setItem("lang", l); } catch { /* ignore */ } };
  const [toasts, setToasts] = useState([]);
  const [unread, setUnread] = useState(0);
  const [aiMode, setAiMode] = useState("");
  const staff = ["officer", "admin", "investigator", "staff", "login"].includes(route[0]);
  const user = useStaff();
  const [menuOpen, setMenuOpen] = useState(false);
  useEffect(() => setMenuOpen(false), [route.join("/")]); // close the menu after navigating

  useEffect(() => { api.health().then((h) => setAiMode(h.ai_mode)).catch(() => setAiMode("offline")); }, []);
  useEffect(() => { if (route[0] === "activity") setUnread(0); }, [route]);

  // The "phone buzzes" moment: poll for new notifications every 6 seconds.
  useEffect(() => {
    if (staff) return undefined;
    const tick = async () => {
      if (!getToken()) return;
      try {
        const fresh = await api.notifications(true);
        if (fresh.length) {
          setToasts((old) => [...fresh, ...old].slice(0, 3));
          setUnread((u) => u + fresh.length);
          try { if (navigator.vibrate) navigator.vibrate([150, 80, 150]); } catch { /* not allowed yet */ }
          fresh.forEach((n) => setTimeout(() => setToasts((o) => o.filter((x) => x.id !== n.id)), 7000));
        }
      } catch { /* offline: try again next tick */ }
    };
    tick();
    const id = setInterval(tick, 6000);
    return () => clearInterval(id);
  }, [staff]);

  let page;
  switch (route[0]) {
    case "report": page = <Report />; break;
    case "ticket": page = <Ticket code={route[1]} />; break;
    case "nearby": page = <Nearby />; break;
    case "activity": case "mine": case "notifications": page = <Activity initial={route[0] === "mine" ? "mine" : "notif"} />; break;
    case "integrity": page = <Integrity />; break;
    case "officer": page = <Officer />; break;
    case "investigator": page = <Investigator />; break;
    case "about": page = <About />; break;
    case "staff": page = <Staff user={user} />; break;
    case "admin": case "city": page = <Admin publicView={route[0] === "city"} />; break;
    default: page = <Home />;
  }

  // Staff pages need the right sign-in. The server checks too; this just shows the right screen.
  if ((PAGE_ROLES[route[0]] && route[0] !== "staff") || route[0] === "login") {
    if (!user) page = <Login next={route[0] === "login" ? "" : route.join("/")} />;
    else if (route[0] === "login") page = <Staff user={user} />;
    else if (!PAGE_ROLES[route[0]].includes(user.role)) page = <NoAccess user={user} />;
  }
  if (route[0] === "staff" && user) page = <Staff user={user} />;

  const fullBleed = route[0] === "nearby";

  return (
    <LangContext.Provider value={{ lang, setLang }}>
      <div className={`app ${staff ? "staff" : "citizen"} ${["integrity", "investigator"].includes(route[0]) ? "theme-violet" : ""}`} lang={lang}>
        <div className="bg-glow" aria-hidden="true" />
        <header className="topbar">
          <a href={staff ? "#/staff" : "#/"} className="brand"><Logo /> <span>{APP_NAME}</span>{staff && <em>Staff</em>}</a>
          {!staff && <MenuBar route={route} />}
          <div className="row gap">
            {aiMode && (
              <span className={`ai-mode ${aiMode}`} title={aiMode === "gemini" ? "Real Gemini AI" : "Mock AI (no key)"}>
                <i />{aiMode === "gemini" ? "Gemini" : aiMode}
              </span>
            )}
            {staff ? <StaffNav route={route} user={user} /> : (
              <select className="lang" value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Language">
                {LANGS.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
              </select>
            )}
            <ThemeToggle />
            <button className="icon-btn menu-btn" onClick={() => setMenuOpen(true)} aria-label="Menu"><Icon name="menu" size={20} /></button>
          </div>
        </header>
        <Drawer open={menuOpen} onClose={() => setMenuOpen(false)} staff={staff} />
        <main className={fullBleed ? "bleed" : ["", "city", "about"].includes(route[0] || "") ? "wide" : ""}>{page}</main>
        {!staff && <TabBar route={route} unread={unread} />}
        {staff && <nav className="staff-mobile-nav" aria-label="Staff navigation"><a href="#/staff"><Icon name="home" size={16}/> Portal</a>{user ? <><a href={`#/${user.role}`}><Icon name="list" size={16}/> Workspace</a><button onClick={() => api.logout().then(() => go("/staff"))}>Sign out</button></> : <a href="#/login"><Icon name="lock" size={16}/> Sign in</a>}<a href="#/">Citizen app</a></nav>}
        <Toasts items={toasts} onClose={(id) => setToasts((o) => o.filter((x) => x.id !== id))} />
      </div>
    </LangContext.Provider>
  );
}
