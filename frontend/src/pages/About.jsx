import { useT } from "../i18n.js";
import { CatIcon, Icon } from "../components/bits.jsx";

const STEPS = [
  ["camera", "Snap it", "Take a photo and say what's wrong, in Sinhala, Tamil or English. Typing or a voice note both work. No account, no name."],
  ["spark", "AI understands it", "Gemini reads the photo and your words: what the problem is, how serious, where exactly. It blurs faces and number plates and merges duplicates."],
  ["building", "We route it", "Plain rules send it to the department that owns it, with a deadline. If the deadline passes, a formal escalation letter goes to the supervisor."],
  ["check", "AI proves it's fixed", "The officer uploads an 'after' photo. The AI compares it with yours and checks the location. Fake fixes are caught; only real fixes close the ticket."],
];

const DEPARTMENTS = [
  ["roads", "Roads", "Council (local) · Provincial RDA (C/D) · RDA (A/B)"],
  ["garbage", "Garbage", "Pradeshiya Sabha / Urban / Municipal Council"],
  ["drains", "Drains", "Local council"],
  ["street_lights", "Street lights", "Local council"],
  ["water_leaks", "Water", "NWSDB"],
  ["electricity", "Power lines", "LECO or CEB"],
  ["public_health", "Dengue & health", "MOH office (PHI)"],
  ["canals", "Canals & tanks", "Irrigation Department"],
  ["pollution", "Pollution", "Central Environmental Authority"],
  ["disaster", "Fallen trees & landslides", "Disaster Management Centre"],
  ["railway", "Railway", "Sri Lanka Railways"],
  ["traffic", "Traffic lights", "Traffic Police"],
];

const PROMISES = [
  "No sign-up: an anonymous ID stays on your phone only",
  "Faces and number plates are blurred before anyone sees a photo",
  "Photo location data (EXIF) is removed",
  "Safe reports: no name, no IP, and the location is blurred to about 100 m",
  "Staff only see their own office or agency, and every case they open is logged",
];

export default function About() {
  const t = useT();
  return (
    <div className="stack about">
      <section className="hero">
        <span className="eyebrow">{t("howItWorks")}</span>
        <h1 className="display">Snap it. We route it. AI proves it's fixed.</h1>
      </section>

      <ol className="how-steps">
        {STEPS.map(([icon, title, body], i) => (
          <li key={title} className="panel">
            <span className="how-n">{i + 1}</span>
            <span className="how-ic"><Icon name={icon} size={24} /></span>
            <h2>{title}</h2>
            <p className="muted">{body}</p>
          </li>
        ))}
      </ol>

      <section className="panel">
        <div className="panel-head"><h2>12 departments, one app</h2></div>
        <ul className="dept-grid">
          {DEPARTMENTS.map(([c, name, who]) => (
            <li key={c}><span className="dept-ic"><CatIcon c={c} /></span><div><strong>{name}</strong><span>{who}</span></div></li>
          ))}
        </ul>
        <p className="hint">Bribery, police misconduct and drug dealing go through <a href="#/integrity">Safe report</a> to CIABOC (1954), the Police Commission (1960) or the police narcotics line (1997).</p>
      </section>

      <section className="panel">
        <div className="panel-head"><h2>Our privacy promises</h2></div>
        <ul className="promises">{PROMISES.map((p) => <li key={p}><Icon name="check" size={16} /> {p}</li>)}</ul>
      </section>

      <section className="panel">
        <div className="panel-head"><h2>Built with</h2></div>
        <p className="muted">Google Gemini (understanding photos, voice and text in 3 languages; verifying fixes) · Google ADK (escalation agent) · FastAPI · React · OpenStreetMap.</p>
        <p className="hint">Built for DevFest Sri Lanka 2026 · AI Kasthiram · Track 1: Government Digitalisation.</p>
      </section>

      <section className="judges-note">
        <Icon name="lock" size={16} />
        <p>
          <strong>For judges:</strong> the staff side (officers, admin, investigators) is a separate site that citizens never see.
          In this demo it's at <a href="#/staff">/#/staff</a>, with one-click demo accounts. In production it would be its own
          address with government sign-in, and the demo accounts are switched off.
        </p>
      </section>
    </div>
  );
}
