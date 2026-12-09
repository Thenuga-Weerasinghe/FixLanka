import { useEffect, useMemo, useState } from "react";
import { api, setToken } from "../api.js";
import { useT } from "../i18n.js";
import LocationPicker from "../components/LocationPicker.jsx";
import VoiceRecorder from "../components/VoiceRecorder.jsx";
import PhotoWithBox from "../components/PhotoWithBox.jsx";
import CameraCapture from "../components/CameraCapture.jsx";
import {
  CATEGORIES, CatIcon, ConfidenceRing, ErrorBox, Icon, Severity, StatusPill, fmtDate, summaryIn,
} from "../components/bits.jsx";
import { useLang } from "../i18n.js";

const REDIRECT_LABEL = {
  crime: "Crime", traffic_offence: "A driver's traffic offence", bribery: "Bribery", service_request: "NIC, passport, certificates",
};
const QUICK = {
  roads: "Pothole on the road", garbage: "Garbage dumped here", drains: "Drain is blocked",
  street_lights: "Street light not working", water_leaks: "Water pipe leaking", electricity: "Power pole or line damaged",
  public_health: "Mosquitoes breeding in stagnant water (dengue risk)", canals: "Canal is blocked and overflowing",
  pollution: "Plastic burning and smoke", disaster: "A fallen tree is blocking the road",
  railway: "Railway level crossing gate broken", traffic: "Traffic light not working at the junction",
  other: "Public facility damaged",
};

// Citizen: a 3-step wizard (photo -> describe -> location), an AI scanning screen, then the result.
export default function Report() {
  const t = useT();
  const [step, setStep] = useState(0);
  const [photos, setPhotos] = useState([]);
  const [cameraOpen, setCameraOpen] = useState(false);
  const [audio, setAudio] = useState(null);
  const [text, setText] = useState("");
  const [loc, setLoc] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const previews = useMemo(() => photos.map((p) => URL.createObjectURL(p)), [photos]);

  function addPhotos(e) {
    const files = [...e.target.files].filter((f) => f.type.startsWith("image/"));
    setPhotos((p) => [...p, ...files].slice(0, 3));
    e.target.value = "";
  }

  async function submit() {
    setError(null);
    if (!photos.length && !audio && !text.trim()) { setError(new Error(t("needSomething"))); setStep(1); return; }
    setBusy(true);
    const started = Date.now();
    try {
      const res = await api.report({ ...loc, text, photos, audio });
      setToken(res.reporter_token);
      // let the scan animation finish its steps so it reads as a process, not a flash
      const wait = Math.max(0, 3200 - (Date.now() - started));
      setTimeout(() => { setResult(res); setBusy(false); }, wait);
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  }

  if (busy) return <Scanning photo={previews[0]} />;
  if (result) {
    return <ReportResult result={result} onAgain={() => {
      setResult(null); setPhotos([]); setAudio(null); setText(""); setStep(0);
    }} />;
  }

  const steps = [t("step1"), t("step2"), t("step3")];
  return (
    <div className="stack wizard">
      <div className="wiz-head">
        <a href="#/" className="icon-btn" aria-label={t("back")}><Icon name="back" size={20} /></a>
        <h1>{t("reportProblem")}</h1>
      </div>
      <ol className="wiz-steps">
        {steps.map((s, i) => (
          <li key={s} className={i < step ? "done" : i === step ? "now" : ""} onClick={() => i < step && setStep(i)}>
            <span>{i < step ? "✓" : i + 1}</span>{s}
          </li>
        ))}
      </ol>

      {step === 0 && (
        <section className="panel">
          {cameraOpen ? (
            <CameraCapture
              onCapture={(file) => { setPhotos((p) => [...p, file].slice(0, 3)); setCameraOpen(false); }}
              onClose={() => setCameraOpen(false)}
            />
          ) : photos.length === 0 ? (
            <div className="stack">
              <button type="button" className="capture" onClick={() => setCameraOpen(true)}>
                <span className="capture-ic"><Icon name="camera" size={44} stroke={1.6} /></span>
                <strong>{t("tapToCapture")}</strong>
                <small>{t("upTo3")}</small>
              </button>
              <label className="btn ghost wide">
                <input type="file" accept="image/*" multiple onChange={addPhotos} hidden />
                🖼️ {t("choosePhoto")}
              </label>
            </div>
          ) : (
            <div className="photo-grid">
              {previews.map((src, i) => (
                <div key={src} className="photo-thumb">
                  <img src={src} alt="" />
                  <button type="button" onClick={() => setPhotos(photos.filter((_, j) => j !== i))} aria-label="remove">✕</button>
                </div>
              ))}
              {photos.length < 3 && (
                <>
                  <button type="button" className="photo-add" onClick={() => setCameraOpen(true)} title={t("tapToCapture")}>
                    <Icon name="camera" size={24} />
                  </button>
                  <label className="photo-add" title={t("choosePhoto")}>
                    <input type="file" accept="image/*" multiple onChange={addPhotos} hidden />
                    <Icon name="plus" size={26} />
                  </label>
                </>
              )}
            </div>
          )}
          <div className="wiz-actions">
            <button type="button" className="link" onClick={() => setStep(1)}>{t("skipPhoto")}</button>
            <button type="button" className="btn primary" disabled={!photos.length} onClick={() => setStep(1)}>{t("next")} →</button>
          </div>
        </section>
      )}

      {step === 1 && (
        <section className="panel">
          <VoiceRecorder value={audio} onChange={setAudio} />
          <div className="divider"><span>{t("orType")}</span></div>
          <div className="quick">
            {CATEGORIES.map((c) => (
              <button type="button" key={c} className="chip btn-chip" onClick={() => setText((x) => (x ? `${x}. ` : "") + QUICK[c])}>
                <CatIcon c={c} /> {t(`cat_${c}`)}
              </button>
            ))}
          </div>
          <textarea rows={3} placeholder={t("describe")} value={text} onChange={(e) => setText(e.target.value)} />
          <ErrorBox error={error} />
          <div className="wiz-actions">
            <button type="button" className="link" onClick={() => setStep(0)}>← {t("back")}</button>
            <button type="button" className="btn primary" onClick={() => setStep(2)}>{t("next")} →</button>
          </div>
        </section>
      )}

      {step === 2 && (
        <section className="panel">
          <LocationPicker value={loc} onChange={setLoc} height={280} />
          <ErrorBox error={error} />
          <button type="button" className="btn primary wide big glow" disabled={!loc} onClick={submit}>
            <Icon name="spark" size={20} /> {t("send")}
          </button>
          <p className="hint center">🔒 {t("anonymousAlways")}</p>
        </section>
      )}
    </div>
  );
}

function Scanning({ photo }) {
  const t = useT();
  const items = ["scan1", "scan2", "scan3", "scan4", "scan5"];
  const [n, setN] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setN((x) => Math.min(items.length, x + 1)), 620);
    return () => clearInterval(id);
  }, []); // eslint-disable-line
  return (
    <div className="scanning stack">
      <div className="scan-frame">
        {photo ? <img src={photo} alt="" /> : <div className="scan-empty"><Icon name="mic" size={56} /></div>}
        {photo && <div className="lens" style={{ backgroundImage: `url(${photo})` }} />}
        <div className="scan-line" />
        <div className="scan-grid" />
        <span className="corner tl" /><span className="corner tr" /><span className="corner bl" /><span className="corner br" />
      </div>
      <h2 className="center">✨ Gemini AI</h2>
      <ul className="scan-steps">
        {items.map((k, i) => (
          <li key={k} className={i < n ? "done" : i === n ? "now" : ""}>
            <span>{i < n ? "✓" : i === n ? <i className="mini-spin" /> : "•"}</span>{t(k)}
          </li>
        ))}
      </ul>
    </div>
  );
}

function ReportResult({ result, onAgain }) {
  const t = useT();
  const { lang } = useLang();
  const { status, ticket } = result;
  const a = result.analysis || {};
  const head = {
    created: { cls: "ok", icon: "check", title: `${t("sentTo")} ${ticket?.office?.name || ""}` },
    merged: { cls: "info", icon: "check", title: t("merged") },
    rejected: { cls: "warn", icon: "x", title: t("rejected") },
    emergency: { cls: "bad", icon: "phone", title: t("emergency") },
  }[status] || { cls: "info", icon: "check", title: status };

  return (
    <div className="stack result">
      <section className={`result-hero ${head.cls}`}>
        <div className="burst" />
        <span className="result-ic"><Icon name={head.icon} size={36} stroke={3} /></span>
        <h1>{head.title}</h1>
        {ticket && <p className="mono">{ticket.code}</p>}
      </section>

      {result.emergency && (
        <section className="panel emergency">
          <div className="call-grid">
            {result.emergency_numbers.map((n) => (
              <a key={n.number} className="call" href={`tel:${n.number}`}><strong>{n.number}</strong><span>{n.name}</span></a>
            ))}
          </div>
        </section>
      )}

      {status === "rejected" && (
        <section className="panel">
          {result.message && <p>{result.message}</p>}
          <h3>{t("tryInstead")}</h3>
          <ul className="redirects">
            {Object.entries(result.redirects || {}).map(([k, v]) => <li key={k}><b>{REDIRECT_LABEL[k] || k}</b><span>{v}</span></li>)}
          </ul>
          <a className="btn violet" href="#/integrity"><Icon name="shield" size={18} /> {t("reportMisconduct")}</a>
        </section>
      )}

      {ticket && (
        <section className="panel ai-panel">
          {ticket.before_photo_url && <PhotoWithBox src={ticket.before_photo_url} box={ticket.ai_outline?.box_2d} label={t("aiOutline")} />}
          <div className="ai-head">
            <div>
              <span className="eyebrow">✨ Gemini</span>
              <h2>{ticket.title}</h2>
              <StatusPill ticket={ticket} />
            </div>
            <ConfidenceRing value={a.confidence ?? ticket.ai_confidence} label={t("aiConfidence")} />
          </div>
          <p className="summary big">{summaryIn(ticket, lang)}</p>
          {ticket.ai_outline?.size_estimate && <p className="size">📏 <b>{t("size")}:</b> {ticket.ai_outline.size_estimate}</p>}
          <dl className="ai-facts">
            <div><dt>{t("aiCategory")}</dt><dd><CatIcon c={ticket.category} /> {t(`cat_${ticket.category}`)}</dd></div>
            <div><dt>{t("aiSeverity")}</dt><dd><Severity value={ticket.severity} /> {ticket.severity}/5</dd></div>
            <div><dt>{t("office")}</dt><dd>🏢 {ticket.office?.name}</dd></div>
            <div><dt>{t("deadline")}</dt><dd>⏱️ {fmtDate(ticket.deadline)}</dd></div>
          </dl>
          {result.follow_up_question && (
            <div className="alert info">💬 <b>{t("followUp")}:</b> {result.follow_up_question}</div>
          )}
        </section>
      )}

      <div className="row gap wrap">
        {ticket && <a className="btn primary" href={`#/ticket/${ticket.code}`}>{t("viewTicket")} →</a>}
        <button className="btn ghost" onClick={onAgain}>+ {t("reportProblem")}</button>
      </div>
    </div>
  );
}
