// Small shared UI pieces: icons, pills, meters, counters, the before/after slider.
import { useEffect, useRef, useState } from "react";
import { media } from "../api.js";
import { useT } from "../i18n.js";

export const CATEGORY_ICON = {
  roads: "🛣️", garbage: "🗑️", drains: "🌊", street_lights: "💡", water_leaks: "🚰", electricity: "⚡",
  public_health: "🦟", canals: "🌾", pollution: "🏭", disaster: "🌳", railway: "🚆", traffic: "🚦", other: "🏛️",
};
export const CATEGORY_COLOR = {
  roads: "#c2410c", garbage: "#4d7c0f", drains: "#0e7490", street_lights: "#b45309", water_leaks: "#0369a1",
  electricity: "#ca8a04", public_health: "#be123c", canals: "#0f766e", pollution: "#57534e", disaster: "#15803d",
  railway: "#7c2d12", traffic: "#b91c1c", other: "#6d28d9",
};

// Hand-drawn line icons (from the Lovable "Monsoon Paper" design), shared by the UI and map markers.
const CAT_PATHS = {
  roads: "M3 7h18M3 18h18M6 12c2-3 10-3 12 0s-2 4-6 4-8-1-6-4ZM5 3l1 2m12-2-1 2M4 21l1-2m14 2-1-2",
  garbage: "M9 3h6l-1 4 4 4 2 8c0 2-16 2-16 0l2-8 4-4-1-4ZM9 7h6M9 12l-1 5m7-5 1 5",
  drains: "M3 5h18v13H3V5Zm4 3v7m5-7v7m5-7v7M3 21c3-2 5 2 8 0s5 2 10 0",
  street_lights: "M10 21V5c0-3 8-3 8 0v2M14 7h8l-2 4h-4l-2-4ZM6 21h8M15 15l-2 2m7-2 2 2",
  water_leaks: "M12 2S4 11 4 16a8 8 0 0 0 16 0c0-5-8-14-8-14ZM8 15c-1 3 1 5 3 5",
  electricity: "M13 2 5 13h6l-1 9 8-11h-6l1-9Z",
  public_health: "M10 12a2 3.5 0 1 0 4 0 2 3.5 0 1 0-4 0ZM12 8.5V6m0 0-2-3m2 3 2-3M10.3 10 4 6.5m9.7 3.5L20 6.5M10.5 14 5 18m8.5-4 5.5 4M12 15.5V21",
  canals: "M2 9c2-2 4 2 6 0s4 2 6 0 4 2 6 0M2 15c2-2 4 2 6 0s4 2 6 0 4 2 6 0M3 4h18M3 20h18",
  pollution: "M3 21V11l5 3v-3l5 3V6h4v15H3ZM7 18h2m3 0h2M15 6c0-2 2-2 2-4m2 4c0-2 2-2 2-4",
  disaster: "M3 21h18M4 18l11-7M15 11a4 4 0 1 0 5.5-3.5A4 4 0 0 0 15 11ZM7 21l-1.5-3M18 13l1 3",
  railway: "M8 3 5 21M16 3l3 18M6.4 8h11.2M5.7 13h12.6M5 18h14",
  traffic: "M8 2h8v15H8V2ZM12 17v5M9 22h6M10.5 5.5a1.5 1.5 0 1 0 3 0 1.5 1.5 0 1 0-3 0ZM10.5 9.5a1.5 1.5 0 1 0 3 0 1.5 1.5 0 1 0-3 0ZM10.5 13.5a1.5 1.5 0 1 0 3 0 1.5 1.5 0 1 0-3 0Z",
  other: "M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0ZM9 10a3 3 0 1 0 6 0 3 3 0 1 0-6 0",
};
export const catSvg = (c) =>
  `<svg class="cat-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${CAT_PATHS[c] || CAT_PATHS.other}"/></svg>`;
export function CatIcon({ c, size }) {
  return (
    <svg className="cat-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true" style={size ? { width: size, height: size } : undefined}>
      <path d={CAT_PATHS[c] || CAT_PATHS.other} />
    </svg>
  );
}

// Round rubber ink stamp ("AI VERIFIED", "NOT FIXED").
export function InkStamp({ children, tone = "", big = false }) {
  return <em className={`ink-stamp ${tone} ${big ? "big" : ""}`}>{children}</em>;
}
export const CATEGORIES = ["roads", "garbage", "drains", "street_lights", "water_leaks", "electricity", "public_health",
  "canals", "pollution", "disaster", "railway", "traffic", "other"];

export function statusColor(t) {
  if (t.status === "fixed") return "var(--ok)";
  if (t.overdue) return "var(--bad)";
  if (t.status === "in_progress") return "var(--info)";
  return "var(--brand)";
}

// ---------- icons (inline SVG, inherit currentColor) ----------
const P = {
  home: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  map: "M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zm0 0v14m6-12v14",
  plus: "M12 5v14M5 12h14",
  bell: "M6 16V11a6 6 0 1 1 12 0v5l2 2H4zM10 20a2 2 0 0 0 4 0",
  shield: "M12 3 4 6v6c0 5 3.4 8.4 8 9 4.6-.6 8-4 8-9V6z",
  camera: "M4 8h3l2-3h6l2 3h3v11H4zM12 17a4 4 0 1 0 0-8 4 4 0 0 0 0 8z",
  mic: "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3",
  pin: "M12 21s-7-6.5-7-12a7 7 0 1 1 14 0c0 5.5-7 12-7 12zm0-9a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  check: "M5 12.5 10 17l9-10",
  x: "M6 6l12 12M18 6 6 18",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  back: "M19 12H5m6 6-6-6 6-6",
  chart: "M4 20V10m6 10V4m6 16v-7m4 7H2",
  lock: "M6 11h12v10H6zM8 11V8a4 4 0 1 1 8 0v3",
  phone: "M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z",
  spark: "M12 3v4m0 10v4M3 12h4m10 0h4M6 6l2.5 2.5m7 7L18 18M6 18l2.5-2.5m7-7L18 6",
  list: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01",
  menu: "M4 7h16M4 12h16M4 17h10",
  sun: "M12 4V2m0 20v-2m8-8h2M2 12h2m13.7-5.7 1.4-1.4M4.9 19.1l1.4-1.4m0-11.4L4.9 4.9m14.2 14.2-1.4-1.4M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10Z",
  moon: "M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z",
  gear: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 0 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 0 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 0 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 0 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z",
  info: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20ZM12 16v-4m0-4h.01",
  text: "M4 7V5h16v2M9 19h6M12 5v14",
  trash: "M3 6h18M8 6V4h8v2m-9 0 1 14h8l1-14",
  building: "M4 21V5l8-3 8 3v16M9 21v-4h6v4M8 9h.01M12 9h.01M16 9h.01M8 13h.01M12 13h.01M16 13h.01",
};
export function Icon({ name, size = 22, stroke = 2, className = "" }) {
  return (
    <svg className={`icon ${className}`} width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={P[name]} />
    </svg>
  );
}

export function Logo({ size = 30 }) {
  return (
    <span className="logo" style={{ width: size, height: size }}>
      <svg viewBox="0 0 32 32" width={size} height={size}>
        <defs>
          <linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#ffcf5c" /><stop offset="1" stopColor="#ff7a18" />
          </linearGradient>
        </defs>
        <rect x="1" y="1" width="30" height="30" rx="9" fill="url(#lg)" />
        <path d="M9 16.5 14 21l9-10" stroke="#0b1020" strokeWidth="3.4" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}

// ---------- status & meters ----------
export function StatusPill({ ticket }) {
  const t = useT();
  return (
    <span className="pills">
      <span className={`pill s-${ticket.status}`}><i />{t(ticket.status)}</span>
      {ticket.overdue && ticket.status !== "fixed" && <span className="pill warn">{t("overdue")}</span>}
      {ticket.escalated && ticket.status !== "fixed" && <span className="pill warn">📨 {t("escalated")}</span>}
    </span>
  );
}

export function Severity({ value }) {
  return (
    <span className="severity" title={`Severity ${value}/5`}>
      {[1, 2, 3, 4, 5].map((i) => <i key={i} className={i <= value ? `on s${value}` : ""} />)}
    </span>
  );
}

export function ConfidenceRing({ value = 0, size = 58, label }) {
  const pct = Math.round((value || 0) * 100);
  return (
    <div className="ring" style={{ width: size, height: size, "--p": pct }}>
      <span>{pct}%</span>
      {label && <small>{label}</small>}
    </div>
  );
}

export function CountUp({ value, decimals = 0, duration = 900 }) {
  const [n, setN] = useState(0);
  const from = useRef(0);
  useEffect(() => {
    if (value == null) return undefined;
    const start = performance.now();
    const a = from.current;
    let raf;
    const step = (now) => {
      const k = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - k, 3);
      setN(a + (value - a) * eased);
      if (k < 1) raf = requestAnimationFrame(step); else from.current = value;
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [value, duration]);
  if (value == null) return <span>–</span>;
  return <span>{n.toFixed(decimals)}</span>;
}

// ---------- progress stepper for a ticket ----------
export function Stepper({ ticket }) {
  const t = useT();
  const ev = (type) => (ticket.timeline || []).find((e) => e.type === type);
  const steps = [
    { key: "stepReported", done: true, at: ticket.created_at },
    { key: "stepAssigned", done: !!ticket.office, at: ev("assigned")?.at },
    { key: "stepWorking", done: ticket.status !== "open", at: ev("in_progress")?.at },
    { key: "stepVerified", done: ticket.status === "fixed", at: ticket.fixed_at },
  ];
  const current = steps.filter((s) => s.done).length;
  return (
    <ol className="stepper">
      {steps.map((s, i) => (
        <li key={s.key} className={`${s.done ? "done" : ""} ${i === current ? "now" : ""}`}>
          <span className="dot">{s.done ? <Icon name="check" size={14} stroke={3} /> : i + 1}</span>
          <span className="lbl">{t(s.key)}</span>
          {s.done && s.at && <span className="when">{timeAgoShort(s.at)}</span>}
        </li>
      ))}
    </ol>
  );
}

// ---------- before / after slider ----------
export function BeforeAfter({ before, after, box, beforeLabel = "Before", afterLabel = "After" }) {
  const [x, setX] = useState(50);
  const el = useRef(null);
  const move = (clientX) => {
    const r = el.current.getBoundingClientRect();
    setX(Math.max(0, Math.min(100, ((clientX - r.left) / r.width) * 100)));
  };
  const okBox = Array.isArray(box) && box.length === 4 && box[2] > box[0];
  return (
    <div className="ba" ref={el}
      onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); move(e.clientX); }}
      onPointerMove={(e) => { if (e.buttons) move(e.clientX); }}>
      <img src={media(after)} alt={afterLabel} draggable="false" />
      <div className="ba-before" style={{ clipPath: `inset(0 ${100 - x}% 0 0)` }}>
        <img src={media(before)} alt={beforeLabel} draggable="false" />
        {okBox && <div className="ai-box" style={{
          top: `${box[0] / 10}%`, left: `${box[1] / 10}%`, height: `${(box[2] - box[0]) / 10}%`, width: `${(box[3] - box[1]) / 10}%`,
        }} />}
      </div>
      <span className="ba-tag l">{beforeLabel}</span>
      <span className="ba-tag r">{afterLabel} ✓</span>
      <div className="ba-handle" style={{ left: `${x}%` }}><span>⟷</span></div>
    </div>
  );
}

// ---------- art tile for tickets without a photo ----------
export function CategoryArt({ category, fixed, small }) {
  const c = CATEGORY_COLOR[category] || "#f5a524";
  return (
    <div className={`cat-art ${small ? "small" : ""}`} style={{ "--c": c }}>
      <CatIcon c={category} />
      {fixed && <em className="stamp-mini">✓</em>}
    </div>
  );
}

// ---------- text helpers ----------
export function summaryIn(ticket, lang) {
  const s = ticket.summary || {};
  return s[lang] && !s[lang].startsWith("[MOCK]") ? s[lang] : s.en;
}

export function fmtDate(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function timeAgoShort(iso) {
  if (!iso) return "";
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "now";
  if (s < 3600) return `${Math.floor(s / 60)}m`;
  if (s < 86400) return `${Math.floor(s / 3600)}h`;
  return `${Math.floor(s / 86400)}d`;
}

export function useTimeAgo() {
  const t = useT();
  return (iso) => {
    const v = timeAgoShort(iso);
    return v === "now" ? t("justNow") : `${v} ${t("ago")}`;
  };
}

export function ErrorBox({ error }) {
  if (!error) return null;
  return <div className="alert error">⚠️ {String(error.message || error)}</div>;
}

export function Spinner({ text }) {
  return <div className="spinner"><span className="dot" /><span className="dot" /><span className="dot" />{text && <p>{text}</p>}</div>;
}

export function Skeleton({ h = 80 }) {
  return <div className="skeleton" style={{ height: h }} />;
}
