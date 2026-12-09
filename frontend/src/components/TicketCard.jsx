import { media } from "../api.js";
import { useLang, useT } from "../i18n.js";
import PhotoWithBox from "./PhotoWithBox.jsx";
import { CatIcon, CategoryArt, Severity, StatusPill, fmtDate, statusColor, summaryIn, useTimeAgo } from "./bits.jsx";

// Ticket in a list (compact) or as a full card with the photo and the AI outline.
export default function TicketCard({ ticket, onOpen, compact, extra }) {
  const t = useT();
  const { lang } = useLang();
  const ago = useTimeAgo();
  const outline = ticket.ai_outline || {};
  if (compact) {
    return (
      <article className="tcard compact" onClick={onOpen} role={onOpen ? "button" : undefined}
        style={{ "--sc": statusColor(ticket) }}>
        {ticket.before_photo_url
          ? <img className="thumb" src={media(ticket.after_photo_url || ticket.before_photo_url)} alt="" />
          : <CategoryArt category={ticket.category} fixed={ticket.status === "fixed"} small />}
        <div className="tbody">
          <div className="row between"><span className="code">{ticket.code}</span><span className="muted xs">{ago(ticket.created_at)}</span></div>
          <h3>{ticket.title}</h3>
          <div className="row gap wrap"><StatusPill ticket={ticket} />
            <span className="chip xs">👥 {ticket.report_count}</span>
            {ticket.status !== "fixed" && ticket.deadline && <span className="chip xs">⏱️ {fmtDate(ticket.deadline)}</span>}
            {ticket.distance_m != null && <span className="chip xs">📍 {ticket.distance_m} m</span>}
          </div>
          {extra}
        </div>
      </article>
    );
  }
  return (
    <article className="tcard full" onClick={onOpen} role={onOpen ? "button" : undefined}>
      {ticket.before_photo_url
        ? <PhotoWithBox src={ticket.before_photo_url} box={outline.box_2d} label={t("aiOutline")} />
        : <CategoryArt category={ticket.category} fixed={ticket.status === "fixed"} />}
      <div className="tbody">
        <div className="row between"><span className="code"><CatIcon c={ticket.category} /> {ticket.code}</span><StatusPill ticket={ticket} /></div>
        <h3>{ticket.title}</h3>
        <p className="summary">{summaryIn(ticket, lang)}</p>
        {outline.size_estimate && <p className="size">📏 <b>{t("size")}:</b> {outline.size_estimate}</p>}
        <div className="row gap wrap">
          <Severity value={ticket.severity} />
          {ticket.office && <span className="chip">🏢 {ticket.office.name}</span>}
          <span className="chip">👥 {ticket.report_count} {t("reports")}</span>
        </div>
        {extra}
      </div>
    </article>
  );
}
