import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useT } from "../i18n.js";
import VoiceRecorder from "../components/VoiceRecorder.jsx";
import LocationPicker from "../components/LocationPicker.jsx";
import { ErrorBox, Icon, Spinner, fmtDate } from "../components/bits.jsx";

const FACT_LABELS = {
  kind: "Type", official_type: "Official", badge_number: "Badge / service no.", rank_or_role: "Rank / role",
  official_name: "Name", station_or_office: "Station / office", date: "Date", time: "Time", place: "Place",
  amount_lkr: "Amount (Rs.)", what_happened_en: "What happened", vehicle_numbers: "Vehicle numbers", witnesses: "Witnesses",
  drug_activity: "Activity", drug_types: "Drugs", time_pattern: "When it happens", near_school: "Near a school",
  people_description: "People / vehicles",
};
const shown = (v) => (v === true ? "Yes" : String(v));

const TOPICS = [
  { id: "bribe", icon: "💰", title: "topicBribe", sub: "topicBribeSub" },
  { id: "drugs", icon: "💊", title: "topicDrugs", sub: "topicDrugsSub" },
  { id: "help", icon: "🤝", title: "topicHelp", sub: "topicHelpSub" },
];

// Leaves instantly for a harmless page and drops this page from history (Back won't return).
// Also: press Esc twice.
export function QuickExit() {
  const t = useT();
  const leave = () => {
    try { sessionStorage.clear(); } catch { /* ignore */ }
    window.location.replace("https://www.google.com/search?q=weather+today");
  };
  useEffect(() => {
    let last = 0;
    const onKey = (e) => {
      if (e.key !== "Escape") return;
      const now = Date.now();
      if (now - last < 800) leave();
      last = now;
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  return (
    <button className="quick-exit no-print" onClick={leave} title="Leave this page instantly (or press Esc twice)">
      <Icon name="x" size={16} stroke={2.6} /> {t("quickExit")}
    </button>
  );
}

const INV_STEPS = [["sent", "invSent"], ["received", "invReceived"], ["investigating", "invInvestigating"], ["closed", "invClosed"]];

// After sending: where the case is, plus an anonymous two-way mailbox with the investigators.
function Tracker({ kase, pin, onUpdate, t }) {
  const [reply, setReply] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const inv = kase.investigation || "";
  const level = inv.startsWith("closed") || inv === "referred" ? 3 : inv === "investigating" ? 2 : inv === "received" ? 1 : 0;
  const act = async (fn) => {
    setBusy(true); setErr(null);
    try { onUpdate(await fn()); } catch (e) { setErr(e); } finally { setBusy(false); }
  };
  return (
    <section className="panel tracker no-print">
      <div className="panel-head">
        <h2>{t("tracker")}</h2>
        <button className="btn ghost sm" disabled={busy} onClick={() => act(() => api.integrityView(kase.case_code, pin))}>↻ {t("refresh")}</button>
      </div>
      <ol className="stepper">
        {INV_STEPS.map(([k, label], i) => (
          <li key={k} className={i < level ? "done" : i === level ? (level === 3 ? "done" : "now") : ""}>
            <span className="dot">{i < level || level === 3 ? "✓" : i + 1}</span>
            <span className="lbl">{i === 3 && level === 3 ? kase.investigation_label.replace("Closed: ", "") : t(label)}</span>
          </li>
        ))}
      </ol>
      <p className="tracker-status"><strong>{kase.investigation_label}</strong>{kase.public_note && <> · {kase.public_note}</>}</p>

      <h3>💬 {t("mailbox")}</h3>
      <p className="hint">{t("mailboxSub")}</p>
      <div className="chat">
        {kase.messages.filter((m) => m.from !== "system").length === 0 && <p className="muted small">{t("noMessages")}</p>}
        {kase.messages.map((m, i) => m.from === "system"
          ? <p key={i} className="sys-msg">• {m.text} · {fmtDate(m.at)}</p>
          : <div key={i} className={`bubble ${m.from === "reporter" ? "citizen" : "ai inv"}`}>
              <small>{m.from === "reporter" ? t("fromYou") : t("fromInvestigators")} · {fmtDate(m.at)}</small>{m.text}
            </div>)}
      </div>
      {!inv.startsWith("closed") && (
        <div className="reply-row">
          <textarea rows={2} placeholder={t("writeReply")} value={reply} onChange={(e) => setReply(e.target.value)} />
          <button className="btn violet" disabled={busy || !reply.trim()}
            onClick={() => act(async () => { const r = await api.integrityReply(kase.case_code, pin, reply); setReply(""); return r; })}>
            <Icon name="lock" size={16} /> {t("sendReply")}
          </button>
        </div>
      )}
      <ErrorBox error={err} />
    </section>
  );
}

function HelpPanel({ t, onBack }) {
  return (
    <div className="stack">
      <section className="help-hero">
        <span className="help-ic">🤝</span>
        <h1>{t("helpTitle")}</h1>
        <p>{t("helpBody")}</p>
        <a className="btn ok big wide" href="tel:1927"><Icon name="phone" size={20} /> {t("helpCall")}</a>
        <small className="muted">NDDCB · National Dangerous Drugs Control Board</small>
      </section>
      <div className="alert danger">🚨 {t("dangerNow")} <a className="btn danger sm" href="tel:119">📞 119</a></div>
      <button className="btn ghost" onClick={onBack}>← {t("changeTopic")}</button>
    </div>
  );
}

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
  const [topic, setTopic] = useState(null);
  const [withPlace, setWithPlace] = useState(false);
  const [showCode, setShowCode] = useState(false);
  const [place, setPlace] = useState(null);

  async function run(fn) {
    setBusy(true); setError(null);
    try { return await fn(); } catch (e) { setError(e); return null; } finally { setBusy(false); }
  }

  async function start() {
    if (!text.trim() && !audio) { setError(new Error(t("intWhat"))); return; }
    if (anonymity === "confidential" && !contact.trim()) { setError(new Error(t("intContact"))); return; }
    const location = topic === "drugs" && withPlace ? place : null;
    const r = await run(() => api.integrityStart({ text, audio, anonymity, contact, location }));
    if (!r) return;
    if (r.status === "help") { setTopic("help"); return; }
    if (r.status === "redirect") { setRedirect(r.message); return; }
    setKase(r); setPin(r.pin); setText(""); setAudio(null); setStep("case");
  }

  async function answer() {
    if (!text.trim() && !audio) return;
    const r = await run(() => api.integrityAnswer(kase.case_code, pin, { text, audio }));
    if (r) { setKase(r); setText(""); setAudio(null); }
  }

  const finalize = async () => { const r = await run(() => api.integrityFinalize(kase.case_code, pin)); if (r) setKase(r); };
  const submitAnon = async () => { const r = await run(() => api.integritySubmit(kase.case_code, pin)); if (r) setKase(r); };
  const markSent = async () => { const r = await run(() => api.integritySent(kase.case_code, pin)); if (r) setKase(r); };
  const openCase = async () => {
    const r = await run(() => api.integrityView(track.code.trim(), track.pin.trim()));
    if (r) { setKase(r); setPin(track.pin.trim()); setShowCode(true); setStep("case"); }
  };

  if (step === "intro") {
    if (topic === "help") return (<><QuickExit /><HelpPanel t={t} onBack={() => setTopic(null)} /></>);
    const drugs = topic === "drugs";
    return (
      <div className="stack">
        <QuickExit />
        <section className="secure-hero">
          <div className="shield-anim"><Icon name="shield" size={46} stroke={1.8} /><span className="lock"><Icon name="lock" size={16} stroke={2.4} /></span></div>
          <span className="eyebrow">🔒 {t("secure")}</span>
          <h1>{t("intTitle")}</h1>
          <p>{t("intIntro")}</p>
          <div className="trust-row"><span>🚫 No name</span><span>🚫 No photo needed</span><span>🚫 No IP stored</span><span>📍 Location blurred</span></div>
        </section>

        {!topic ? (
          <section className="stack topics">
            <h2>{t("intPick")}</h2>
            {TOPICS.map((tp) => (
              <button key={tp.id} className={`topic t-${tp.id}`} onClick={() => { setTopic(tp.id); setRedirect(""); }}>
                <span className="topic-ic">{tp.icon}</span>
                <span><strong>{t(tp.title)}</strong><small>{t(tp.sub)}</small></span>
                <Icon name="arrow" size={18} />
              </button>
            ))}
          </section>
        ) : (
          <>
            <div className="topic-chosen">
              <span>{TOPICS.find((x) => x.id === topic).icon} <strong>{t(TOPICS.find((x) => x.id === topic).title)}</strong></span>
              <button className="link" onClick={() => setTopic(null)}>{t("changeTopic")}</button>
            </div>
            {drugs && <div className="alert info">🛡️ {t("drugSafety")}</div>}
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
              <textarea rows={5} placeholder={drugs ? t("drugWhat") : t("intWhat")} value={text} onChange={(e) => setText(e.target.value)} />
              <VoiceRecorder value={audio} onChange={setAudio} />
            </section>
            {drugs && (
              <section className="panel">
                <label className="toggle">
                  <input type="checkbox" checked={withPlace} onChange={(e) => setWithPlace(e.target.checked)} />
                  <span /> {t("drugAddPlace")}
                </label>
                {withPlace && <LocationPicker value={place} onChange={setPlace} height={200} />}
                <p className="hint">📍 {t("drugBlur")}</p>
              </section>
            )}
            {redirect && <div className="alert info">{redirect}</div>}
            <ErrorBox error={error} />
            {busy ? <Spinner /> : <button className="btn violet wide big" onClick={start}><Icon name="lock" size={18} /> {t("intStart")}</button>}
            <p className="hint">⚖️ Making a false report is an offence. The investigating body, not this app, decides what happened.</p>
          </>
        )}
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
      <QuickExit />
      {kase.anonymity === "confidential" ? (
        <section className="case-box no-print">
          <h2>{t("intCase")}</h2>
          <div className="case-ids">
            <div><small>Code</small><strong>{kase.case_code}</strong></div>
            <div><small>PIN</small><strong>{pin}</strong></div>
          </div>
          <p className="hint">✍️ {t("intWriteDown")}</p>
          <p className="case-route"><span className="pill s-in_progress"><i />{status}</span> → {kase.body_name}</p>
        </section>
      ) : (
        <section className="case-box anon no-print">
          <h2>🔒 Anonymous Report</h2>
          <p className="hint">No personal details are stored. Once submitted, it goes straight to {kase.body_name}.</p>
          {showCode ? (
            <>
              <div className="case-ids">
                <div><small>Code</small><strong>{kase.case_code}</strong></div>
                <div><small>PIN</small><strong>{pin}</strong></div>
              </div>
              <p className="hint">✍️ {t("intWriteDown")}</p>
            </>
          ) : (
            <button className="btn ghost wide get-code" onClick={() => setShowCode(true)}>
              🔑 {t("getCode")}<small>{t("getCodeSub")}</small>
            </button>
          )}
          <p className="case-route"><span className="pill s-in_progress"><i />{status}</span> → {kase.body_name}</p>
        </section>
      )}

      {kase.status === "sent" && <Tracker kase={kase} pin={pin} onUpdate={setKase} t={t} />}

      {kase.safety_note && <div className="alert info no-print">🛡️ {kase.safety_note}</div>}
      {kase.has_location && <p className="hint no-print">📍 Location saved as an area of about 100 m, never an exact point.</p>}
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
                {kase.status === "ready" ? (kase.body === "pnb" ? "Prepare my report" : t("intPrepare")) : t("intSkip")}
              </button>
            </div>
          )}
        </section>
      ) : null}

      <section className="panel no-print">
        <h3>What we have so far</h3>
        <dl className="facts">
          {Object.entries(kase.facts || {}).filter(([k, v]) => FACT_LABELS[k] && v).map(([k, v]) => (
            <div key={k}><dt>{FACT_LABELS[k]}</dt><dd>{shown(v)}</dd></div>
          ))}
        </dl>
      </section>

      {letter && (
        <>
          <section className="panel letter print-area">
            <div className="row between no-print">
              <h2>📄 {kase.body === "pnb" ? "Information report" : "Complaint"}</h2>
              <div className="seg">
                <button className={letterLang === "en" ? "on" : ""} onClick={() => setLetterLang("en")}>English</button>
                <button className={letterLang === "si" ? "on" : ""} onClick={() => setLetterLang("si")}>සිංහල</button>
              </div>
            </div>
            <p><strong>To:</strong> {letter.to}</p>
            <p><strong>Subject:</strong> {letter.subject}</p>
            <pre className="letter-body" lang={letterLang}>{letterLang === "si" ? letter.body_si : letter.body_en}</pre>
          </section>
          {letter.delivered ? (
            <div className="sent-anon no-print">
              <span className="sent-ic"><Icon name="check" size={26} stroke={3} /></span>
              <div><strong>{t("sentAnon")} → {letter.to}</strong><p>{kase.anonymity === "confidential" || showCode ? t("sentAnonSub") : t("sentAnonNoTrack")}</p></div>
            </div>
          ) : (
            <button className="btn violet big wide no-print" onClick={submitAnon} disabled={busy}>
              <Icon name="lock" size={18} /> {t("sendAnon")}
              <small className="btn-sub">{t("sendAnonSub")}</small>
            </button>
          )}
          <details className="panel no-print">
            <summary>{t("otherWays")}</summary>
            <ul className="ways">
              <li><button className="btn ghost sm" onClick={() => window.print()}>🖨️ {t("intPrint")}</button>
                <span>✅ Anonymous if you post it with no return address.</span></li>
              <li><a className="btn ghost sm" href={`tel:${kase.hotline}`}>📞 {t("intCall")} {kase.hotline}</a>
                <span>⚠️ They may see your phone number. Hide caller ID or use a public phone.</span></li>
              {mailto && <li><a className="btn ghost sm" href={mailto}>✉️ {t("intEmail")}</a>
                <span>❌ Not anonymous: it's sent from your own email address.</span></li>}
            </ul>
            {kase.status === "prepared" && <button className="btn ghost sm" onClick={markSent}>✅ {t("intSent")}</button>}
          </details>
          <ErrorBox error={error} />
        </>
      )}
      <p className="hint no-print">⚖️ {kase.warning}</p>
    </div>
  );
}
