import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { useStaff } from "../staff.js";
import { api, media } from "../api.js";
import PhotoWithBox from "../components/PhotoWithBox.jsx";
import Timeline from "../components/Timeline.jsx";
import MapView from "../components/MapView.jsx";
import {
  CATEGORIES, CatIcon, CategoryArt, ConfidenceRing, CountUp, ErrorBox, Icon, Severity, Spinner, fmtDate, statusColor,
  timeAgoShort,
} from "../components/bits.jsx";

const ROAD_TYPES = ["national", "provincial", "local", "unknown", "not_road"];
const STATUS_LABEL = { open: "Open", in_progress: "In progress", fixed: "Fixed ✓" };

const OFFICER_CATEGORIES = {"roads": "Roads & footpaths", "garbage": "Waste management", "drains": "Drainage & manholes", "street_lights": "Street lighting", "water_leaks": "Water supply", "electricity": "Electrical infrastructure", "public_health": "Public health", "canals": "Waterways", "pollution": "Environmental pollution", "disaster": "Emergency hazards", "railway": "Rail infrastructure", "traffic": "Traffic management", "other": "Public facilities"};
const categoryName = c => OFFICER_CATEGORIES[c] || "Other public services";
const severityName = n => ["Not assessed", "Low", "Minor", "Moderate", "High", "Critical"][n] || "Not assessed";
const officerTitle = t => ({"Manhole cover missing on footpath":"Missing manhole cover – footpath", "Garbage dumped near bus halt":"Illegal waste dumping near bus stop", "Street light out at junction":"Streetlight outage at junction", "Bus halt roof is broken":"Damaged bus stop shelter roof", "Broken road edge near temple":"Damaged road edge near temple"}[t.title] || t.title);

// Service request management: KPIs, priority queue (list or map), ticket workbench, AI verdict.
export default function Officer() {
  const [offices, setOffices] = useState([]);
  const me = useStaff();
  const locked = me?.role === "officer";
  const [officeId, setOfficeId] = useState(() => {
    if (me?.role === "officer") return String(me.office_id);
    try { return localStorage.getItem("office_id") || ""; } catch { return ""; }
  });
  const [inbox, setInbox] = useState(null);
  const [selected, setSelected] = useState(null);
  const [filter, setFilter] = useState("active");
  const [view, setView] = useState("list");
  const [error, setError] = useState(null);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");

  useEffect(() => { api.offices().then((o) => { setOffices(o); if (!officeId && o[0]) setOfficeId(String(o[0].id)); }).catch(setError); }, []); // eslint-disable-line
  const loadInbox = () => officeId && api.inbox(officeId).then(setInbox).catch(setError);
  useEffect(() => {
    try { localStorage.setItem("office_id", officeId); } catch { /* ignore */ }
    setInbox(null); setSelected(null); loadInbox();
    const id = setInterval(loadInbox, 8000);
    return () => clearInterval(id);
  }, [officeId]); // eslint-disable-line

  const list = inbox || [];
  useEffect(() => {
    if (!selected && inbox && inbox.length && window.innerWidth > 900) {
      const first = inbox.find((x) => x.status !== "fixed") || inbox[0];
      setSelected(first.code);
    }
  }, [inbox]); // eslint-disable-line
  const k = {
    open: list.filter((t) => t.status === "open").length,
    working: list.filter((t) => t.status === "in_progress").length,
    overdue: list.filter((t) => t.overdue && t.status !== "fixed").length,
    fixed: list.filter((t) => t.status === "fixed").length,
  };
  const shown = useMemo(() => list.filter(t => (filter === "all" || (filter === "active" ? t.status !== "fixed" : filter === "overdue" ? t.overdue && t.status !== "fixed" : t.status === "fixed")) && (category === "all" || t.category === category) && [t.title, officerTitle(t), t.code, categoryName(t.category)].join(" ").toLowerCase().includes(query.trim().toLowerCase())), [list, filter, category, query]);
  const metrics = [["brand", "list", "Open requests", k.open], ["info", "gear", "In progress", k.working], ["bad", "bell", "Overdue", k.overdue], ["ok", "check", "Verified fixed", k.fixed]];
  return <div className="officer officer-v2">
    <div className="officer-breadcrumb"><a href="#/staff">Staff portal</a><span>/</span><span>Officer workspace</span></div>
    <header className="officer-head"><div><span className="eyebrow">Municipal service operations</span><h1>Service requests</h1>{locked ? <p className="office-identity"><Icon name="building" size={17}/> {me.office}</p> : <select className="office-select" aria-label="Select office" value={officeId} onChange={e=>setOfficeId(e.target.value)}>{offices.map(o=><option key={o.id} value={o.id}>{o.name}</option>)}</select>}</div><div className="officer-live"><i/> {inbox ? "Request queue updated" : "Loading requests"}</div></header>
    <div className="kpis wide officer-metrics">{metrics.map(([tone,icon,label,value])=><div key={label} className={`kpi ${tone}`}><span className="metric-label">{label}</span><b><CountUp value={value}/></b><span className="metric-icon"><Icon name={icon} size={20}/></span></div>)}</div>
    <ErrorBox error={error}/>
    <div className="split"><section className="queue panel"><div className="queue-heading"><div><h2>Request queue</h2><p>{shown.length} {shown.length===1?"request":"requests"} displayed</p></div><div className="seg officer-view"><button aria-label="List view" className={view==="list"?"on":""} onClick={()=>setView("list")}><Icon name="list" size={17}/></button><button aria-label="Map view" className={view==="map"?"on":""} onClick={()=>setView("map")}><Icon name="map" size={17}/></button></div></div>
      <div className="officer-search"><input aria-label="Search requests" placeholder="Search by title or request ID" value={query} onChange={e=>setQuery(e.target.value)}/><select aria-label="Filter category" value={category} onChange={e=>setCategory(e.target.value)}><option value="all">All categories</option>{CATEGORIES.map(c=><option key={c} value={c}>{categoryName(c)}</option>)}</select></div>
      <div className="seg officer-tabs">{[["active","Active"],["overdue","Overdue"],["fixed","Fixed"],["all","All"]].map(([v,l])=><button key={v} aria-pressed={filter===v} className={filter===v?"on":""} onClick={()=>setFilter(v)}>{l}</button>)}</div>
      {!inbox?<Spinner/>:view==="map"?<MapView tickets={shown} height={520} onPick={t=>setSelected(t.code)}/>:shown.length===0?<div className="empty"><p>No requests match these filters.</p></div>:<ul className="qlist">{shown.map(t=><li key={t.id} className={selected===t.code?"sel":""}><button className="request-row" aria-pressed={selected===t.code} onClick={()=>{setSelected(t.code);if(window.innerWidth<=900)requestAnimationFrame(()=>document.querySelector(".officer-v2 .detail")?.scrollIntoView({behavior:"smooth",block:"start"}));}}><span className="request-icon" data-category={t.category}><CatIcon c={t.category} size={22}/></span><div className="q-main"><div className="request-category">{categoryName(t.category)} <span>{t.code}</span></div><strong>{officerTitle(t)}</strong><div className="q-meta"><span className={`severity-label severity-${t.severity}`}>{severityName(t.severity)} priority</span><span>{t.report_count} reports</span><span className={t.overdue&&t.status!=="fixed"?"bad-text":""}>{t.status==="fixed"?"Resolved":"Due "+fmtDate(t.deadline)}</span></div><div className="request-tags"><span className={`pill s-${t.status}`}><i/>{STATUS_LABEL[t.status]}</span>{t.escalated&&t.status!=="fixed"&&<span className="pill warn">Escalated</span>}{t.is_critical&&t.status!=="fixed"&&t.severity!==5&&<span className="pill crit">Critical</span>}</div></div><Icon name="arrow" size={16} className="request-arrow"/></button></li>)}</ul>}
    </section><section className="detail panel"><div className="detail-label"><Icon name="list" size={17}/> Request details</div>{selected?<TicketWork key={selected} code={selected} offices={offices} onChange={loadInbox}/>:<div className="empty"><p>Select a request to view details.</p></div>}</section></div></div>;
}

function VerdictModal({ v, before, after, category, onClose }) {
  const ok = v.verdict === "fixed";
  return createPortal(
    <div className="modal" onClick={onClose}>
      <div className={`modal-card ${ok ? "ok" : "bad"}`} onClick={(e) => e.stopPropagation()}>
        <div className="verdict-photos">
          <figure>{before ? <img src={media(before)} alt="" /> : <CategoryArt category={category} />}<figcaption>Before</figcaption></figure>
          <figure><img src={after} alt="" /><figcaption>After (submitted)</figcaption></figure>
          <em className={`verdict-stamp ${ok ? "ok" : "bad"}`}>{ok ? "VERIFIED ✓" : v.verdict === "wrong_place" ? "WRONG PLACE ✗" : v.verdict === "unclear" ? "UNCLEAR ?" : "NOT FIXED ✗"}</em>
        </div>
        <div className="row between gap">
          <div>
            <span className="eyebrow">Gemini verdict</span>
            <p className="verdict-reason">{v.reason_en}</p>
            {v.reason_si && !v.reason_si.includes("mock") && <p className="muted" lang="si">{v.reason_si}</p>}
            {ok && v.notified != null && <p className="ok-text">{v.notified} citizens notified</p>}
            {!ok && <p className="bad-text">The ticket stays open. Citizens are not notified.</p>}
          </div>
          <ConfidenceRing value={v.confidence} label="confidence" />
        </div>
        <button className="btn primary wide" onClick={onClose}>OK</button>
      </div>
    </div>,
    document.body
  );
}

function TicketWork({ code, offices, onChange }) {
  const me = useStaff();
  const [t, setT] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [officer, setOfficer] = useState(() => { try { return localStorage.getItem("officer_name") || "Engineer"; } catch { return "Engineer"; } });
  const [photo, setPhoto] = useState(null);
  const [where, setWhere] = useState("site");
  const [verdict, setVerdict] = useState(null);
  const [edit, setEdit] = useState(null);
  const preview = useMemo(() => (photo ? URL.createObjectURL(photo) : null), [photo]);

  const [dl, setDl] = useState(null);
  const load = () => api.ticket(code).then((x) => { setT(x); setEdit({ category: x.category, road_type: x.road_type, severity: x.severity, office_id: x.office?.id }); }).catch(setError);
  useEffect(() => { load(); }, [code]); // eslint-disable-line

  async function run(fn) {
    setBusy(true); setError(null);
    try { const r = await fn(); await load(); onChange(); return r; } catch (e) { setError(e); return null; } finally { setBusy(false); }
  }

  async function position() {
    if (where === "site") return { lat: t.lat, lng: t.lng };
    if (where === "far") return { lat: t.lat + 0.01, lng: t.lng };
    return new Promise((resolve) => (navigator.geolocation
      ? navigator.geolocation.getCurrentPosition((p) => resolve({ lat: p.coords.latitude, lng: p.coords.longitude }),
        () => resolve({ lat: null, lng: null }), { timeout: 8000 })
      : resolve({ lat: null, lng: null })));
  }

  async function submitFix() {
    if (!photo) { setError(new Error("Add the AFTER photo first.")); return; }
    try { localStorage.setItem("officer_name", officer); } catch { /* ignore */ }
    const pos = await position();
    const r = await run(() => api.submitFix(t.id, { photo, ...pos, officer }));
    if (r) setVerdict({ ...r.verdict, after: preview });
  }

  if (!t) return error ? <ErrorBox error={error} /> : <Spinner />;
  const outline = t.ai_outline || {};

  return (
    <div className="stack">
      {verdict && <VerdictModal v={verdict} before={t.before_photo_url} after={verdict.after} category={t.category} onClose={() => { setVerdict(null); setPhoto(null); }} />}
      <div className="row between gap">
        <div>
          <span className="mono muted xs">{t.code} · {t.lat.toFixed(5)}, {t.lng.toFixed(5)}</span>
          <div className="request-category">{categoryName(t.category)}</div><h2>{officerTitle(t)}</h2>
        </div>
        <span className={`pill s-${t.status}`}><i />{STATUS_LABEL[t.status]}</span>
      </div>
      <div className={`photos-compare ${t.after_photo_url ? "two" : ""}`}>
        {t.before_photo_url ? <PhotoWithBox src={t.before_photo_url} box={outline.box_2d} label="AI outline" caption="Before" />
          : <div className="request-no-photo"><Icon name="camera" size={25}/><strong>No initial photo attached</strong><span>Review the request description and location.</span></div>}
        {t.after_photo_url && <PhotoWithBox src={t.after_photo_url} caption="After (verified)" />}
      </div>
      <div className="ai-panel inner">
        <div className="ai-head">
          <div>
            <span className="eyebrow">AI-assisted assessment</span>
            <p>{t.summary.en}</p>
            {t.summary.si && !t.summary.si.startsWith("[MOCK]") && <p className="muted" lang="si">{t.summary.si}</p>}
          </div>
          <ConfidenceRing value={t.ai_confidence} label="confidence" />
        </div>
        {outline.size_estimate && <p className="size"><b>Size / repair estimate:</b> {outline.size_estimate}</p>}
        <dl className="ai-facts">
          <div><dt>Severity</dt><dd><span className={`severity-label severity-${t.severity}`}>{severityName(t.severity)} · {t.severity}/5</span></dd></div>
          <div><dt>Reports</dt><dd>Reports: {t.report_count}</dd></div>
          <div><dt>Deadline {t.deadline_changes > 0 && <span className="muted">· changed {t.deadline_changes}×</span>}</dt>
            <dd className={t.overdue && t.status !== "fixed" ? "bad-text" : ""}>
              {fmtDate(t.deadline)}
              {t.status !== "fixed" && <button className="link" onClick={() => setDl(dl ? null : { date: t.deadline.slice(0, 10), reason: "" })}>{dl ? "Cancel" : "Change"}</button>}
            </dd></div>
          <div><dt>Location</dt><dd><a target="_blank" rel="noreferrer" href={`https://www.google.com/maps?q=${t.lat},${t.lng}`}>Open in Maps ↗</a></dd></div>
        </dl>
      </div>

      {dl && (
        <section className="deadline-box">
          <h3>Set repair deadline</h3>
          <p className="hint">The AI suggested a deadline from the severity. You know the real situation: set the date you can commit to.
            Citizens will see the new date and your reason on the timeline, and it goes into the audit log.</p>
          <div className="form-grid">
            <label>New deadline<input type="date" value={dl.date} min={new Date(Date.now() + 864e5).toISOString().slice(0, 10)}
              onChange={(e) => setDl({ ...dl, date: e.target.value })} /></label>
            <label>Reason (shown to citizens)<input value={dl.reason} placeholder="e.g. Waiting for asphalt delivery"
              onChange={(e) => setDl({ ...dl, reason: e.target.value })} /></label>
          </div>
          <div className="chips-row">
            {[["+3 days", 3], ["+1 week", 7], ["+2 weeks", 14]].map(([l, d]) => (
              <button key={l} className="chip" onClick={() => setDl({ ...dl, date: new Date(Date.parse(t.deadline) + d * 864e5).toISOString().slice(0, 10) })}>{l}</button>
            ))}
          </div>
          <button className="btn primary" disabled={busy || dl.reason.trim().length < 5}
            onClick={async () => { const r = await run(() => api.setDeadline(t.id, `${dl.date}T17:00:00+05:30`, dl.reason)); if (r) setDl(null); }}>
            Save new deadline
          </button>
        </section>
      )}

      <ErrorBox error={error} />

      {t.status !== "fixed" && (
        <section className="work">
          <div className="row gap wrap">
            <span className="chip">Assigned: {me?.name}</span>
            {t.status === "open" && <button className="btn ghost" disabled={busy} onClick={() => run(() => api.startWork(t.id, officer))}>Start work</button>}
          </div>
          <label className="drop">
            <input type="file" accept="image/*" capture="environment" hidden onChange={(e) => setPhoto(e.target.files[0] || null)} />
            {preview ? <img src={preview} alt="" /> : <><Icon name="camera" size={30} /><strong>Upload the AFTER photo</strong><small>The AI compares it with the citizen's photo</small></>}
          </label>
          <div className="seg">
            <button className={where === "site" ? "on" : ""} onClick={() => setWhere("site")}>At the problem</button>
            <button className={where === "gps" ? "on" : ""} onClick={() => setWhere("gps")}>Use my GPS</button>
            <button className={where === "far" ? "on" : ""} onClick={() => setWhere("far")}>Demo: 1 km away</button>
          </div>
          {busy ? <Spinner text="Gemini is comparing before and after…" /> : (
            <button className="btn primary wide big glow" onClick={submitFix}><Icon name="spark" size={18} /> Submit fix for AI verification</button>
          )}
        </section>
      )}

      {edit && (
        <details className="sub-panel">
          <summary>Review and correct classification</summary>
          <div className="form-grid">
            <label>Category<select value={edit.category} onChange={(e) => setEdit({ ...edit, category: e.target.value })}>{CATEGORIES.map((c) => <option key={c} value={c}>{categoryName(c)}</option>)}</select></label>
            <label>Road type<select value={edit.road_type} onChange={(e) => setEdit({ ...edit, road_type: e.target.value })}>{ROAD_TYPES.map((c) => <option key={c}>{c}</option>)}</select></label>
            <label>Severity<select value={edit.severity} onChange={(e) => setEdit({ ...edit, severity: +e.target.value })}>{[1, 2, 3, 4, 5].map((s) => <option key={s}>{s}</option>)}</select></label>
            <label>Office<select value={edit.office_id || ""} onChange={(e) => setEdit({ ...edit, office_id: +e.target.value })}>{offices.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}</select></label>
          </div>
          <button className="btn ghost" disabled={busy} onClick={() => run(() => api.override(t.id, { ...edit, officer, note: "Corrected in dashboard" }))}>Save correction</button>
        </details>
      )}

      {t.status !== "fixed" && !t.escalated && (
        <button className="link small" disabled={busy} onClick={() => run(() => api.makeOverdue(t.id))}>Demo: mark ticket overdue</button>
      )}

      <details className="sub-panel" open>
        <summary>Timeline</summary>
        <Timeline events={t.timeline} />
      </details>
    </div>
  );
}
