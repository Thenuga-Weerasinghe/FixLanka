import { useEffect, useState } from "react";
import { api, getToken, setToken } from "../api.js";
import { useLang, useT } from "../i18n.js";
import PhotoWithBox from "../components/PhotoWithBox.jsx";
import Timeline from "../components/Timeline.jsx";
import MapView from "../components/MapView.jsx";
import {
  BeforeAfter, CatIcon, InkStamp, CategoryArt, ConfidenceRing, ErrorBox, Icon, Severity, Skeleton, StatusPill, Stepper,
  fmtDate, summaryIn,
} from "../components/bits.jsx";

// Citizen: one ticket. Before/after slider, progress, AI analysis, actions, timeline.
export default function Ticket({ code }) {
  const t = useT();
  const { lang } = useLang();
  const [ticket, setTicket] = useState(null);
  const [error, setError] = useState(null);
  const [msg, setMsg] = useState("");

  const load = () => api.ticket(code).then(setTicket).catch(setError);
  useEffect(() => { load(); const id = setInterval(load, 10000); return () => clearInterval(id); }, [code]); // eslint-disable-line

  async function act(fn, okMsg) {
    setError(null); setMsg("");
    try { const r = await fn(); if (r?.reporter_token) setToken(r.reporter_token); setMsg(okMsg || r?.message || ""); await load(); }
    catch (e) { setError(e); }
  }

  if (error && !ticket) return <ErrorBox error={error} />;
  if (!ticket) return <div className="stack"><Skeleton h={260} /><Skeleton h={90} /><Skeleton h={200} /></div>;
  const outline = ticket.ai_outline || {};
  const fixedWithPhotos = ticket.before_photo_url && ticket.after_photo_url;

  return (
    <div className="stack ticket-page">
      <div className="wiz-head">
        <a href="#/" className="icon-btn" aria-label={t("back")}><Icon name="back" size={20} /></a>
        <span className="code big"><CatIcon c={ticket.category} /> {ticket.code}</span>
        <StatusPill ticket={ticket} />
      </div>

      <div className="t-hero">
        {fixedWithPhotos ? (
          <>
            <BeforeAfter before={ticket.before_photo_url} after={ticket.after_photo_url} box={outline.box_2d}
              beforeLabel={t("before")} afterLabel={t("after")} />
            <p className="hint center">↔ {t("dragCompare")}</p>
          </>
        ) : ticket.before_photo_url ? (
          <PhotoWithBox src={ticket.before_photo_url} box={outline.box_2d} label={t("aiOutline")} />
        ) : <CategoryArt category={ticket.category} fixed={ticket.status === "fixed"} />}
        {ticket.status === "fixed" && <InkStamp big>AI<br />{t("verified")}<br />✓</InkStamp>}
      </div>

      <h1>{ticket.title}</h1>
      <Stepper ticket={ticket} />

      <section className="panel ai-panel">
        <div className="ai-head">
          <div>
            <span className="eyebrow">✨ Gemini AI</span>
            <p className="summary big">{summaryIn(ticket, lang)}</p>
          </div>
          <ConfidenceRing value={ticket.ai_confidence} label={t("aiConfidence")} />
        </div>
        {outline.size_estimate && <p className="size">📏 <b>{t("size")}:</b> {outline.size_estimate}</p>}
        <dl className="ai-facts">
          <div><dt>{t("aiSeverity")}</dt><dd><Severity value={ticket.severity} /> {ticket.severity}/5</dd></div>
          <div><dt>{t("office")}</dt><dd>🏢 {ticket.office?.name}</dd></div>
          <div><dt>{t("peopleReported")}</dt><dd>👥 {ticket.report_count}</dd></div>
          <div><dt>{ticket.status === "fixed" ? t("fixedOn") : t("deadline")}</dt><dd>⏱️ {fmtDate(ticket.status === "fixed" ? ticket.fixed_at : ticket.deadline)}{ticket.status !== "fixed" && ticket.deadline_changes > 0 && <span className="pill warn">changed {ticket.deadline_changes}×</span>}</dd></div>
        </dl>
      </section>

      {msg && <div className="alert success">✓ {msg}</div>}
      <ErrorBox error={error} />

      <div className="action-row">
        {ticket.status !== "fixed" && (
          <button className="btn primary" onClick={() => act(() => api.metoo(ticket.id))}>🙋 {t("meToo")}</button>
        )}
        <button className="btn ghost" onClick={() => act(() => {
          if (!getToken()) throw new Error("Report or press 'I saw it too' first, so the app can notify you.");
          return api.follow({ ticket_id: ticket.id });
        }, t("following"))}>🔔 {t("follow")}</button>
        {ticket.status === "fixed" && (
          <button className="btn danger" onClick={() => act(() => api.reopen(ticket.id, "Problem is back"))}>↩️ {t("reopen")}</button>
        )}
      </div>

      <section className="panel map-panel">
        <MapView tickets={[ticket]} center={{ lat: ticket.lat, lng: ticket.lng }} zoom={17} height={170} interactive={false} />
      </section>

      <section className="panel">
        <h2>{t("timeline")}</h2>
        <Timeline events={ticket.timeline} />
      </section>
    </div>
  );
}
