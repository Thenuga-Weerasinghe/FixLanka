import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { api, DEMO_LOCATION } from "../api.js";
import { useStaff } from "../staff.js";
import { TILE_ATTR, TILE_URL } from "../components/MapView.jsx";
import { CountUp, ErrorBox, Icon, Spinner, timeAgoShort } from "../components/bits.jsx";

const timeAgo = (iso) => { const v = timeAgoShort(iso); return v === "now" ? "just now" : `${v} ago`; };

const BODY = {
  pnb: { label: "Drugs", icon: "💊", cls: "b-pnb" },
  ciaboc: { label: "Bribery", icon: "💰", cls: "b-ciaboc" },
  npc: { label: "Police conduct", icon: "👮", cls: "b-npc" },
};
const INV_OPTIONS = [
  ["received", "Received"], ["investigating", "Investigating"], ["closed_action", "Closed: action taken"],
  ["closed_insufficient", "Closed: not enough evidence"], ["referred", "Referred elsewhere"],
];
const INV_LABEL = Object.fromEntries(INV_OPTIONS);

// Investigator controls: status the reporter sees + the anonymous mailbox.
function CaseWork({ d, onChange }) {
  const [status, setStatus] = useState(d.investigation || "received");
  const [note, setNote] = useState(d.public_note || "");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const act = async (fn) => {
    setBusy(true); setErr(null);
    try { onChange(await fn()); } catch (e) { setErr(e); } finally { setBusy(false); }
  };
  return (
    <div className="case-work">
      <div className="cw-col">
        <h4>Status the reporter sees</h4>
        <div className="seg">{INV_OPTIONS.map(([k, l]) => <button key={k} className={status === k ? "on" : ""} onClick={() => setStatus(k)}>{l}</button>)}</div>
        <input placeholder="Short note for the reporter (optional, no names)" value={note} onChange={(e) => setNote(e.target.value)} />
        <button className="btn violet sm" disabled={busy} onClick={() => act(() => api.integritySetStatus(d.case_code, status, note))}>Update status</button>
      </div>
      <div className="cw-col">
        <h4>💬 Anonymous mailbox <span className="muted xs">· the reporter reads it with their code + PIN</span></h4>
        <div className="chat">
          {d.messages.length === 0 && <p className="muted small">No messages yet.</p>}
          {d.messages.map((m, i) => m.from === "system"
            ? <p key={i} className="sys-msg">• {m.text}</p>
            : <div key={i} className={`bubble ${m.from === "investigator" ? "citizen" : "ai inv"}`}><small>{m.from === "investigator" ? "You (investigator)" : "Reporter"}</small>{m.text}</div>)}
        </div>
        <div className="reply-row">
          <textarea rows={2} placeholder="Ask the reporter a question" value={msg} onChange={(e) => setMsg(e.target.value)} />
          <button className="btn violet sm" disabled={busy || !msg.trim()}
            onClick={() => act(async () => { const r = await api.integrityAsk(d.case_code, msg); setMsg(""); return r; })}>Send</button>
        </div>
      </div>
      <ErrorBox error={err} />
    </div>
  );
}

const LEVEL_COLOR = { hotspot: "#ff5d6c", pattern: "#fbbf24", single: "#9b7bff" };
const LABELS = {
  what_happened_en: "What happened", place: "Place", time_pattern: "When", drug_types: "Drugs",
  drug_activity: "Activity", people_description: "People / vehicles", badge_number: "Badge", station_or_office: "Station / office",
  amount_lkr: "Amount (Rs.)", date: "Date", official_type: "Official", vehicle_numbers: "Vehicles", witnesses: "Witnesses",
};

// Hotspot map: a soft circle per area (300 m) plus a glowing count badge.
function HotspotMap({ hotspots, cases, focus }) {
  const el = useRef(null);
  const map = useRef(null);
  const layer = useRef(null);
  useEffect(() => {
    map.current = L.map(el.current, { zoomControl: true }).setView([DEMO_LOCATION.lat, DEMO_LOCATION.lng], 15);
    L.tileLayer(TILE_URL, { maxZoom: 19, attribution: TILE_ATTR }).addTo(map.current);
    layer.current = L.layerGroup().addTo(map.current);
    return () => map.current.remove();
  }, []);
  useEffect(() => {
    layer.current.clearLayers();
    const pts = [];
    hotspots.forEach((h) => {
      const c = LEVEL_COLOR[h.level];
      L.circle([h.lat, h.lng], { radius: 300, color: c, weight: 1.5, fillColor: c, fillOpacity: h.level === "hotspot" ? 0.22 : 0.12, dashArray: h.level === "single" ? "4 6" : null }).addTo(layer.current);
      const icon = L.divIcon({
        className: "hs-mark", iconSize: [46, 46], iconAnchor: [23, 23],
        html: `<div class="hs ${h.level}" style="--hc:${c}"><b>${h.reports}</b>${h.near_school ? "<i>🏫</i>" : ""}</div>`,
      });
      L.marker([h.lat, h.lng], { icon }).addTo(layer.current)
        .bindTooltip(`${h.level === "hotspot" ? "🔥 Hotspot" : h.level === "pattern" ? "⚠️ Pattern" : "Single report"} · ${h.reports} report${h.reports > 1 ? "s" : ""}${h.drug_types.length ? " · " + h.drug_types.join(", ") : ""}`, { direction: "top", offset: [0, -20] });
      pts.push([h.lat, h.lng]);
    });
    cases.filter((c) => c.lat != null && c.body !== "pnb").forEach((c) => {
      const icon = L.divIcon({ className: "hs-mark", iconSize: [28, 28], iconAnchor: [14, 14], html: `<div class="hs small">${BODY[c.body]?.icon || "•"}</div>` });
      L.marker([c.lat, c.lng], { icon }).addTo(layer.current).bindTooltip(`${c.case_code} · ${BODY[c.body]?.label}`, { direction: "top" });
      pts.push([c.lat, c.lng]);
    });
    if (pts.length) map.current.fitBounds(pts, { padding: [60, 60], maxZoom: 16, animate: false });
  }, [hotspots, cases]);
  useEffect(() => { if (focus) map.current.flyTo([focus.lat, focus.lng], 17, { duration: 0.8 }); }, [focus]);
  return <div ref={el} className="map" style={{ height: 420 }} />;
}

export default function Investigator() {
  const [cases, setCases] = useState(null);
  const [pat, setPat] = useState(null);
  const [error, setError] = useState(null);
  const [open, setOpen] = useState(null);
  const [detail, setDetail] = useState({});
  const me = useStaff();
  const toggle = (code) => {
    if (open === code) { setOpen(null); return; }
    setOpen(code);
    if (!detail[code]) api.integrityCase(code).then((d) => setDetail((x) => ({ ...x, [code]: d }))).catch(setError);
  };
  const [focus, setFocus] = useState(null);

  const reload = () => Promise.all([api.integrityCases(), api.integrityPatterns()])
    .then(([c, p]) => { setCases(c); setPat(p); }).catch(setError);
  useEffect(() => {
    reload();
    const id = setInterval(reload, 15000);
    return () => clearInterval(id);
  }, []); // eslint-disable-line

  const list = cases || [];
  if (error) return <ErrorBox error={error} />;
  if (!cases || !pat) return <Spinner />;

  const hot = pat.hotspots.filter((h) => h.level === "hotspot").length;
  const schools = pat.hotspots.filter((h) => h.near_school && h.reports > 1).length;

  return (
    <div className="stack">
      <div className="officer-head">
        <div>
          <span className="eyebrow">Restricted · Investigator workspace</span>
          <h1>{me?.agency === "pnb" ? "Narcotics intelligence" : me?.agency === "npc" ? "Police conduct complaints" : "Bribery & corruption complaints"}</h1>
          <p className="small">{me?.agency_name} · signed in as <b className="mono">{me?.username}</b></p>
          <p className="muted small">Anonymous reports, grouped by AI into patterns. A pattern is a reason to look, never proof.</p>
        </div>
      </div>
      <div className="kpis wide">
        <div className="kpi violet"><b><CountUp value={cases.length} /></b><span>Cases for your agency</span></div>
        {me?.agency === "pnb" ? (
          <>
            <div className="kpi bad"><b><CountUp value={hot} /></b><span>Drug hotspots</span></div>
            <div className="kpi bad"><b><CountUp value={schools} /></b><span>Patterns near schools</span></div>
            <div className="kpi info"><b><CountUp value={cases.filter((c) => c.near_school).length} /></b><span>Reports near schools</span></div>
          </>
        ) : (
          <>
            <div className="kpi brand"><b><CountUp value={pat.badge_patterns.length} /></b><span>Repeat badge numbers</span></div>
            <div className="kpi info"><b><CountUp value={cases.filter((c) => c.status === "sent").length} /></b><span>Received</span></div>
            <div className="kpi ok"><b><CountUp value={cases.filter((c) => c.anonymity === "anonymous").length} /></b><span>Fully anonymous</span></div>
          </>
        )}
      </div>

      <div className="split">
        <section className="panel map-panel inv-map">
          <HotspotMap hotspots={pat.hotspots} cases={cases} focus={focus} />
          <div className="map-legend static">
            <span className="lg"><i style={{ background: LEVEL_COLOR.hotspot }} /> 3+ reports</span>
            <span className="lg"><i style={{ background: LEVEL_COLOR.pattern }} /> 2 reports</span>
            <span className="lg"><i style={{ background: LEVEL_COLOR.single }} /> 1 report</span>
          </div>
        </section>
        <div className="stack">
          {me?.agency === "pnb" && <section className="panel">
            <h2>Drug activity patterns</h2>
            {pat.hotspots.filter((h) => h.reports > 1).length === 0 && <p className="muted">No area has more than one report yet.</p>}
            {pat.hotspots.filter((h) => h.reports > 1).map((h, i) => (
              <button key={i} className={`hotspot-card ${h.level}`} onClick={() => setFocus({ ...h, k: Date.now() })}>
                <div className="row between">
                  <strong>{h.level === "hotspot" ? "HOTSPOT" : "PATTERN"} · {h.reports} separate reports</strong>
                  {h.near_school && <span className="pill crit">🏫 Near a school</span>}
                </div>
                {h.places.length > 0 && <p className="small">Location: {h.places.join(" · ")}</p>}
                {h.time_patterns.length > 0 && <p className="small muted">🕒 {h.time_patterns.join(" · ")}</p>}
                <div className="pills">{h.drug_types.map((d) => <span key={d} className="pill">{d}</span>)}<span className="pill">latest {timeAgo(h.latest)}</span></div>
              </button>
            ))}
          </section>}
          {me?.agency !== "pnb" && <section className="panel">
            <h2>👮 Same badge, separate complaints</h2>
            {pat.badge_patterns.length === 0 && <p className="muted">No badge number appears in more than one complaint.</p>}
            {pat.badge_patterns.map((b) => (
              <div key={b.badge} className="badge-card">
                <span className="badge-no mono">{b.badge}</span>
                <div><strong>{b.reports} complaints</strong><p className="small muted">{[...b.kinds, ...b.stations].join(" · ")}</p></div>
              </div>
            ))}
          </section>}
        </div>
      </div>

      <section className="panel">
        <div className="row between wrap gap">
          <h2>📂 Cases</h2>
          <span className="chip">🔍 Opening a case is logged</span>
        </div>
        {list.length === 0 && <p className="muted">No cases here yet.</p>}
        <ul className="case-list">
          {list.map((c) => {
            const b = BODY[c.body] || { label: c.body, icon: "•", cls: "" };
            const isOpen = open === c.case_code;
            return (
              <li key={c.case_code} className={`${b.cls} ${isOpen ? "open" : ""}`}>
                <button className="case-row" onClick={() => toggle(c.case_code)}>
                  <span className="case-ic">{b.icon}</span>
                  <span className="case-main">
                    <strong>{c.summary || "(no summary yet)"}</strong>
                    <span className="small muted mono">{c.case_code} · {b.label} · {timeAgo(c.created_at)}{c.same_badge_reports > 1 ? ` · badge in ${c.same_badge_reports} complaints` : ""}</span>
                  </span>
                  <span className="case-pills">
                    {c.new_replies > 0 && <span className="pill crit">💬 {c.new_replies} new</span>}
                    <span className={`pill ${c.investigation?.startsWith("closed") ? "s-fixed" : c.investigation ? "s-in_progress" : "s-open"}`}><i />{INV_LABEL[c.investigation] || (c.status === "sent" ? "New" : c.status)}</span>
                  </span>
                </button>
                {isOpen && !detail[c.case_code] && <Spinner />}
                {isOpen && detail[c.case_code] && ((d) => (
                  <div className="case-detail">
                    <dl className="facts">
                      {Object.entries(LABELS).filter(([k]) => d.facts[k]).map(([k, l]) => (
                        <div key={k}><dt>{l}</dt><dd>{String(d.facts[k])}</dd></div>
                      ))}
                      {d.facts.near_school && <div><dt>Near a school</dt><dd>Yes 🏫</dd></div>}
                      <div><dt>Goes to</dt><dd>{d.body_name} ({d.hotline})</dd></div>
                      <div><dt>Reporter</dt><dd>{d.anonymity === "confidential" ? `Confidential: ${d.contact || "-"}` : "Fully anonymous"}</dd></div>
                      {d.lat != null && <div><dt>Area (~100 m)</dt><dd className="mono">{d.lat}, {d.lng}</dd></div>}
                    </dl>
                    <div className="chat">
                      {d.conversation.slice(0, 6).map((m, i) => <div key={i} className={`bubble ${m.role}`}>{m.text}</div>)}
                    </div>
                    {d.letter && <p className="small">📄 <strong>{d.letter.subject}</strong>{d.letter.delivered && <span className="pill s-fixed" style={{ marginLeft: 8 }}><i />received via FixLanka, sender unknown</span>}</p>}
                    <CaseWork d={d} onChange={(nd) => { setDetail((x) => ({ ...x, [c.case_code]: nd })); reload(); }} />
                  </div>
                ))(detail[c.case_code])}
              </li>
            );
          })}
        </ul>
        <p className="hint"><Icon name="shield" size={14} /> Reporters are never identified. No IP, device or exact location is stored. Patterns help decide where to look; only an investigation can establish facts.</p>
      </section>
    </div>
  );
}
