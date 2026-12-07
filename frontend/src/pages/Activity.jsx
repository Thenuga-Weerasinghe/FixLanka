import { useEffect, useState } from "react";
import { api, getToken } from "../api.js";
import { useT } from "../i18n.js";
import TicketCard from "../components/TicketCard.jsx";
import { Skeleton, useTimeAgo } from "../components/bits.jsx";
import { go } from "../router.js";

const KIND = { new: "📝", duplicate: "🔗", metoo: "🙋", rejected: "✋", emergency: "🚨" };

// Citizen: notifications and my reports (identified only by the anonymous token on this phone).
export default function Activity({ initial = "notif" }) {
  const t = useT();
  const ago = useTimeAgo();
  const [tab, setTab] = useState(initial);
  const [notes, setNotes] = useState(getToken() ? null : []);
  const [mine, setMine] = useState(getToken() ? null : []);

  useEffect(() => {
    if (!getToken()) return;
    api.notifications(false).then(setNotes).catch(() => setNotes([]));
    api.myReports().then(setMine).catch(() => setMine([]));
  }, []);

  return (
    <div className="stack">
      <h1>{t("tabActivity")}</h1>
      <div className="seg big">
        <button className={tab === "notif" ? "on" : ""} onClick={() => setTab("notif")}>🔔 {t("notifTab")}</button>
        <button className={tab === "mine" ? "on" : ""} onClick={() => setTab("mine")}>📋 {t("reportsTab")}</button>
      </div>
      {tab === "notif" && (!notes ? <><Skeleton h={70} /><Skeleton h={70} /></> : notes.length === 0
        ? <div className="empty"><span>🔕</span><p>{t("noNotifications")}</p></div>
        : <ul className="notif-list">{notes.map((n) => (
          <li key={n.id} className={n.title.startsWith("Fixed") ? "good" : n.title.startsWith("Escalated") ? "warn" : ""}>
            <span className="n-ic">{n.title.startsWith("Fixed") ? "✅" : n.title.startsWith("Escalated") ? "📨" : n.title.startsWith("Already") ? "🔗" : "📝"}</span>
            <div><strong>{n.title}</strong><p>{n.body}</p><time>{ago(n.at)}</time></div>
          </li>))}</ul>)}
      {tab === "mine" && (!mine ? <><Skeleton h={80} /><Skeleton h={80} /></> : mine.length === 0
        ? <div className="empty"><span>📭</span><p>{t("noReports")}</p><a className="btn primary" href="#/report">+ {t("reportProblem")}</a></div>
        : mine.map((r, i) => r.ticket ? (
          <TicketCard key={i} ticket={r.ticket} compact onOpen={() => go(`/ticket/${r.ticket.code}`)}
            extra={<p className="hint">{KIND[r.kind]} {ago(r.created_at)}</p>} />
        ) : (
          <article key={i} className="tcard compact plain">
            <span className="cat-art small"><span>{KIND[r.kind]}</span></span>
            <div className="tbody"><h3>{r.text || "(photo / voice)"}</h3>{r.reject_reason && <p className="hint">{r.reject_reason}</p>}<p className="hint">{ago(r.created_at)}</p></div>
          </article>
        )))}
    </div>
  );
}
