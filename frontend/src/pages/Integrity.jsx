import { useState } from "react";
import { api } from "../api.js";
import { useT } from "../i18n.js";
import VoiceRecorder from "../components/VoiceRecorder.jsx";
import { ErrorBox, Icon, Spinner } from "../components/bits.jsx";

const FACT_LABELS = {
  kind: "Type", official_type: "Official", badge_number: "Badge / service no.", rank_or_role: "Rank / role",
  official_name: "Name", station_or_office: "Station / office", date: "Date", time: "Time", place: "Place",
  amount_lkr: "Amount (Rs.)", what_happened_en: "What happened", vehicle_numbers: "Vehicle numbers", witnesses: "Witnesses",
};

// Integrity mode: anonymous complaint about bribery or misconduct. Nothing is stored on the phone:
// the citizen keeps the case code + PIN. No photo or evidence needed.
export default function Integrity() {
  const t = useT();
  const [step, setStep] = useState("intro");
  const [anonymity, setAnonymity] = useState("anonymous");
  const [contact, setContact] = useState("");
  const [text, setText] = useState("");
  const [audio, setAudio] = useState(null);
  const [kase, setKase] = useState(null);
  const [pin, setPin] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [redirect, setRedirect] = useState("");
  const [track, setTrack] = useState({ code: "", pin: "" });
  const [letterLang, setLetterLang] = useState("en");

  async function run(fn) {
    setBusy(true); setError(null);
    try { return await fn(); } catch (e) { setError(e); return null; } finally { setBusy(false); }
  }

  async function start() {
    if (!text.trim() && !audio) { setError(new Error(t("intWhat"))); return; }
    const r = await run(() => api.integrityStart({ text, audio, anonymity, contact }));
    if (!r) return;
    if (r.status === "redirect") { setRedirect(r.message); return; }
    setKase(r); setPin(r.pin); setText(""); setAudio(null); setStep("case");
  }

  async function answer() {
    if (!text.trim() && !audio) return;
    const r = await run(() => api.integrityAnswer(kase.case_code, pin, { text, audio }));
    if (r) { setKase(r); setText(""); setAudio(null); }
  }

  const finalize = async () => { const r = await run(() => api.integrityFinalize(kase.case_code, pin)); if (r) setKase(r); };
  const markSent = async () => { const r = await run(() => api.integritySent(kase.case_code, pin)); if (r) setKase(r); };
  const openCase = async () => {
    const r = await run(() => api.integrityView(track.code.trim(), track.pin.trim()));
    if (r) { setKase(r); setPin(track.pin.trim()); setStep("case"); }
  };

  if (step === "intro") {
    return (
      <div className="stack">
        <section className="secure-hero">
          <div className="shield-anim"><Icon name="shield" size={46} stroke={1.8} /><span className="lock"><Icon name="lock" size={16} stroke={2.4} /></span></div>
          <span className="eyebrow">🔒 {t("secure")}</span>
          <h1>{t("intTitle")}</h1>
          <p>{t("intIntro")}</p>
          <div className="trust-row"><span>🚫 No name</span><span>🚫 No photo needed</span><span>🚫 No IP stored</span><span>✅ CIABOC · NPC</span></div>
        </section>
        <section className="panel">
          <label className={`choice ${anonymity === "anonymous" ? "on" : ""}`}>
            <input type="radio" checked={anonymity === "anonymous"} onChange={() => setAnonymity("anonymous")} />
            <span><strong>{t("intAnonymous")}</strong><small>{t("intAnonymousSub")}</small></span>
          </label>
          <label className={`choice ${anonymity === "confidential" ? "on" : ""}`}>
            <input type="radio" checked={anonymity === "confidential"} onChange={() => setAnonymity("confidential")} />
            <span><strong>{t("intConfidential")}</strong><small>{t("intConfidentialSub")}</small></span>
          </label>
          {anonymity === "confidential" && (
            <input placeholder={t("intContact")} value={contact} onChange={(e) => setContact(e.target.value)} />
          )}
        </section>
        <section className="panel">
          <textarea rows={5} placeholder={t("intWhat")} value={text} onChange={(e) => setText(e.target.value)} />
          <VoiceRecorder value={audio} onChange={setAudio} />
        </section>
        {redirect && <div className="alert info">{redirect}</div>}
        <ErrorBox error={error} />
        {busy ? <Spinner /> : <button className="btn violet wide big" onClick={start}><Icon name="lock" size={18} /> {t("intStart")}</button>}
        <p className="hint">⚖️ Making a false complaint is an offence. The investigating body, not this app, decides what happened.</p>
        <details className="panel">
          <summary>{t("intTrack")}</summary>
          <div className="row gap wrap">
            <input placeholder="IC-XXXXXXXX" value={track.code} onChange={(e) => setTrack({ ...track, code: e.target.value })} />
            <input placeholder="PIN" inputMode="numeric" value={track.pin} onChange={(e) => setTrack({ ...track, pin: e.target.value })} />
            <button className="btn ghost" onClick={openCase}>{t("intTrackBtn")}</button>
          </div>
        </details>
      </div>
    );
  }

  const status = t("intStatus")[kase.status] || kase.status;
  const letter = kase.letter;
  const mailto = letter && kase.email
    ? `mailto:${kase.email}?subject=${encodeURIComponent(letter.subject)}&body=${encodeURIComponent(letter.body_en)}`
    : null;

  return (
    <div className="stack">
      <section className="case-box no-print">
        <h2>{t("intCase")}</h2>
        <div className="case-ids">
          <div><small>Code</small><strong>{kase.case_code}</strong></div>
          <div><small>PIN</small><strong>{pin}</strong></div>
        </div>
        <p className="hint">✍️ {t("intWriteDown")}</p>
        <p className="case-route"><span className="pill s-in_progress"><i />{status}</span> → {kase.body_name}</p>
      </section>

      {kase.urgent && (
        <div className="alert danger no-print">
          ⏰ {kase.urgent_message} <a className="btn danger" href={`tel:${kase.hotline}`}>📞 {t("intCall")} {kase.hotline}</a>
        </div>
      )}

      {kase.status === "interviewing" || kase.status === "ready" ? (
        <section className="panel chat no-print">
          {kase.conversation.map((m, i) => (
            <div key={i} className={`bubble ${m.role}`}>{m.text}</div>
          ))}
          {kase.status === "interviewing" && (
            <>
              <textarea rows={2} placeholder={t("intYourAnswer")} value={text} onChange={(e) => setText(e.target.value)} />
              <VoiceRecorder value={audio} onChange={setAudio} />
            </>
          )}
          <ErrorBox error={error} />
          {busy ? <Spinner /> : (
            <div className="row gap wrap">
              {kase.status === "interviewing" && <button className="btn primary" onClick={answer}>{t("intAnswer")}</button>}
              <button className={`btn ${kase.status === "ready" ? "primary big" : "link"}`} onClick={finalize}>
                {kase.status === "ready" ? t("intPrepare") : t("intSkip")}
              </button>
            </div>
          )}
        </section>
      ) : null}

      <section className="panel no-print">
        <h3>What we have so far</h3>
        <dl className="facts">
          {Object.entries(kase.facts || {}).filter(([k, v]) => FACT_LABELS[k] && v).map(([k, v]) => (
            <div key={k}><dt>{FACT_LABELS[k]}</dt><dd>{String(v)}</dd></div>
          ))}
        </dl>
      </section>

      {letter && (
        <>
          <section className="panel letter print-area">
            <div className="row between no-print">
              <h2>📄 Complaint</h2>
              <div className="seg">
                <button className={letterLang === "en" ? "on" : ""} onClick={() => setLetterLang("en")}>English</button>
                <button className={letterLang === "si" ? "on" : ""} onClick={() => setLetterLang("si")}>සිංහල</button>
              </div>
            </div>
            <p><strong>To:</strong> {letter.to}</p>
            <p><strong>Subject:</strong> {letter.subject}</p>
            <pre className="letter-body" lang={letterLang}>{letterLang === "si" ? letter.body_si : letter.body_en}</pre>
          </section>
          <div className="row gap wrap no-print">
            {mailto && <a className="btn primary" href={mailto}>✉️ {t("intEmail")}</a>}
            <button className="btn ghost" onClick={() => window.print()}>🖨️ {t("intPrint")}</button>
            <a className="btn ghost" href={`tel:${kase.hotline}`}>📞 {t("intCall")} {kase.hotline}</a>
            {kase.status === "prepared" && <button className="btn ghost" onClick={markSent}>✅ {t("intSent")}</button>}
          </div>
          <ErrorBox error={error} />
        </>
      )}
      <p className="hint no-print">⚖️ {kase.warning}</p>
    </div>
  );
}
