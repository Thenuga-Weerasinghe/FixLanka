import { media } from "../api.js";
import { fmtDate } from "./bits.jsx";

const ICON = {
  created: "📝", assigned: "🏢", merged: "🔗", metoo: "🙋", in_progress: "🛠️", fix_submitted: "📸",
  fix_rejected: "❌", verified: "✅", reopened: "↩️", escalated: "📨", ai_override: "✏️", deadline_changed: "📅",
};
const LABEL = {
  created: "Reported", assigned: "Sent to office", merged: "Duplicate report merged", metoo: "Someone else saw it too",
  in_progress: "Work started", fix_submitted: "Officer uploaded a fix photo", fix_rejected: "AI rejected the fix",
  verified: "AI verified the fix", reopened: "Reopened by a citizen", escalated: "Escalated to the supervisor",
  ai_override: "Officer corrected the AI",
  deadline_changed: "Deadline changed by the office",
};

export default function Timeline({ events }) {
  return (
    <ol className="timeline">
      {[...(events || [])].reverse().map((e, i) => (
        <li key={i} className={`ev ev-${e.type}`}>
          <span className="ev-icon">{ICON[e.type] || "•"}</span>
          <div className="ev-main">
            <div className="ev-title">{LABEL[e.type] || e.type}</div>
            <div className="ev-when">{fmtDate(e.at)}{e.actor && e.actor !== "system" ? ` · ${e.actor}` : ""}</div>
            {e.note && e.type !== "created" && <div className="ev-note">{e.note}</div>}
            {e.photo_url && e.type === "fix_submitted" && <img className="ev-photo" src={media(e.photo_url)} alt="" loading="lazy" />}
          </div>
        </li>
      ))}
    </ol>
  );
}
