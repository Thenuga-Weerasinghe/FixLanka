import { useEffect, useState } from "react";
import { APP_NAME } from "../api.js";
import { LANGS, useLang, useT } from "../i18n.js";
import { setPref, usePrefs } from "../prefs.js";
import { Icon, Logo } from "./bits.jsx";

const HELP_LINES = [
  ["119", "Police emergency"], ["110", "Fire & rescue"], ["1990", "Suwa Seriya ambulance"],
  ["117", "Disaster Management Centre"], ["1927", "Drug help (NDDCB)"], ["1954", "Bribery Commission"],
];

// Slide-in menu: places, settings (language, theme, text size, motion), help lines, privacy.
export function Drawer({ open, onClose, staff }) {
  const t = useT();
  const { lang, setLang } = useLang();
  const p = usePrefs();
  const [confirm, setConfirm] = useState(false);
  const [forgot, setForgot] = useState(false);

  useEffect(() => {
    if (!open) { setConfirm(false); return undefined; }
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const forget = () => {
    if (!confirm) { setConfirm(true); return; }
    ["reporter_token", "staff_session", "fixlanka_seen_notifs"].forEach((k) => { try { localStorage.removeItem(k); } catch { /* ignore */ } });
    window.dispatchEvent(new Event("staff-change"));
    setConfirm(false); setForgot(true);
  };
  const link = (href, icon, label) => (
    <a href={href} onClick={onClose} className="dr-link"><Icon name={icon} size={19} /> <span>{label}</span><Icon name="arrow" size={15} /></a>
  );
  const seg = (key, options) => (
    <div className="seg big">
      {options.map(([v, label, icon]) => (
        <button key={v} className={p[key] === v ? "on" : ""} onClick={() => setPref(key, v)}>{icon && <Icon name={icon} size={15} />} {label}</button>
      ))}
    </div>
  );

  return (
    <div className={`drawer-wrap ${open ? "open" : ""}`} aria-hidden={!open}>
      <div className="drawer-backdrop" onClick={onClose} />
      <aside className="drawer" role="dialog" aria-label={t("menu")}>
        <div className="dr-head">
          <span className="brand"><Logo /> {APP_NAME}</span>
          <button className="icon-btn" onClick={onClose} aria-label="Close"><Icon name="x" size={18} /></button>
        </div>
        <p className="dr-tag">Snap it. We route it. AI proves it's fixed.</p>

        <h4>{t("menuExplore")}</h4>
        <nav className="dr-nav">
          {link("#/", "home", t("tabHome"))}
          {link("#/report", "camera", t("reportProblem"))}
          {link("#/nearby", "map", t("tabMap"))}
          {link("#/activity", "bell", t("myActivity"))}
          {link("#/integrity", "shield", t("safeReport"))}
          {link("#/city", "chart", t("transparency"))}
          {link("#/about", "info", t("howItWorks"))}
          {link("#/staff", "lock", t("staffPortal"))}
        </nav>

        <h4><Icon name="gear" size={14} /> {t("settings")}</h4>
        <div className="dr-setting"><span>{t("language")}</span>
          <div className="seg big">{LANGS.map((l) => <button key={l.id} className={lang === l.id ? "on" : ""} onClick={() => setLang(l.id)}>{l.label}</button>)}</div>
        </div>
        <div className="dr-setting"><span>{t("theme")}</span>
          {seg("theme", [["light", t("themeLight"), "sun"], ["dark", t("themeDark"), "moon"], ["auto", t("themeAuto")]])}
        </div>
        <div className="dr-setting"><span>{t("textSize")}</span>
          {seg("textSize", [["normal", `A · ${t("textNormal")}`], ["large", `A+ · ${t("textLarge")}`]])}
        </div>
        <label className="toggle dr-toggle">
          <input type="checkbox" checked={p.reduceMotion} onChange={(e) => setPref("reduceMotion", e.target.checked)} />
          <span /> {t("reduceMotion")}
        </label>

        <h4><Icon name="phone" size={14} /> {t("emergencyNumbers")}</h4>
        <div className="dr-help">
          {HELP_LINES.map(([n, label]) => <a key={n} href={`tel:${n}`}><b>{n}</b><span>{label}</span></a>)}
        </div>

        {!staff && (
          <>
            <h4><Icon name="lock" size={14} /> {t("privacy")}</h4>
            <button className={`btn ${confirm ? "danger" : "ghost"} wide`} onClick={forget}>
              <Icon name="trash" size={16} /> {confirm ? t("tapAgain") : t("forgetMe")}
            </button>
            <p className="hint">{forgot ? `✅ ${t("forgotten")}` : t("forgetMeSub")}</p>
          </>
        )}
        <p className="dr-foot">Built for DevFest Sri Lanka 2026 · AI Kasthiram</p>
      </aside>
    </div>
  );
}

// Desktop menu bar links (hidden on phones, where the tab bar + drawer do the job).
export function MenuBar({ route }) {
  const t = useT();
  const item = (path, label) => <a href={`#/${path}`} className={route[0] === path ? "on" : ""}>{label}</a>;
  return (
    <nav className="menubar">
      {item("nearby", t("tabMap"))}
      {item("city", t("transparency"))}
      {item("integrity", t("safeReport"))}
      {item("about", t("howItWorks"))}
      {item("staff", t("staffPortal"))}
    </nav>
  );
}

export function ThemeToggle() {
  const p = usePrefs();
  const dark = document.documentElement.dataset.theme === "dark";
  return (
    <button className="icon-btn theme-btn" title={dark ? "Light mode" : "Dark mode"} aria-label="Toggle dark mode"
      onClick={() => setPref("theme", dark ? "light" : "dark")} data-v={p.theme}>
      <Icon name={dark ? "sun" : "moon"} size={18} />
    </button>
  );
}
