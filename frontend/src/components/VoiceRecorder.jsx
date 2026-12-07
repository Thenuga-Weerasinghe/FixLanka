import { useRef, useState } from "react";
import { useT } from "../i18n.js";

// Records in the browser and converts to 16 kHz mono WAV, which Gemini accepts directly
// (so the server doesn't need ffmpeg). Falls back to the original recording if conversion fails.
async function toWav(blob) {
  const buf = await blob.arrayBuffer();
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const decoded = await ctx.decodeAudioData(buf);
  ctx.close();
  const rate = 16000;
  const off = new OfflineAudioContext(1, Math.ceil(decoded.duration * rate), rate);
  const src = off.createBufferSource();
  src.buffer = decoded;
  src.connect(off.destination);
  src.start();
  const pcm = (await off.startRendering()).getChannelData(0);
  const out = new DataView(new ArrayBuffer(44 + pcm.length * 2));
  const str = (o, s) => [...s].forEach((c, i) => out.setUint8(o + i, c.charCodeAt(0)));
  str(0, "RIFF"); out.setUint32(4, 36 + pcm.length * 2, true); str(8, "WAVE"); str(12, "fmt ");
  out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
  out.setUint32(24, rate, true); out.setUint32(28, rate * 2, true); out.setUint16(32, 2, true);
  out.setUint16(34, 16, true); str(36, "data"); out.setUint32(40, pcm.length * 2, true);
  pcm.forEach((s, i) => out.setInt16(44 + i * 2, Math.max(-1, Math.min(1, s)) * 0x7fff, true));
  return new Blob([out], { type: "audio/wav" });
}

export default function VoiceRecorder({ value, onChange, compact }) {
  const t = useT();
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [level, setLevel] = useState(0);
  const [error, setError] = useState("");
  const rec = useRef(null);
  const timer = useRef(null);
  const raf = useRef(null);

  async function start() {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      // live level meter for the animated rings
      const ac = new (window.AudioContext || window.webkitAudioContext)();
      const an = ac.createAnalyser();
      an.fftSize = 256;
      ac.createMediaStreamSource(stream).connect(an);
      const data = new Uint8Array(an.frequencyBinCount);
      const tick = () => { an.getByteFrequencyData(data); setLevel(data.reduce((a, b) => a + b, 0) / data.length / 128); raf.current = requestAnimationFrame(tick); };
      tick();
      const chunks = [];
      const mr = new MediaRecorder(stream);
      mr.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      mr.onstop = async () => {
        cancelAnimationFrame(raf.current); ac.close();
        stream.getTracks().forEach((tr) => tr.stop());
        const raw = new Blob(chunks, { type: mr.mimeType || "audio/webm" });
        try { onChange(await toWav(raw)); } catch { onChange(raw); }
      };
      rec.current = mr;
      mr.start();
      setRecording(true);
      setSeconds(0);
      timer.current = setInterval(() => setSeconds((s) => s + 1), 1000);
    } catch {
      setError("Microphone not available here (it needs localhost or https). Type instead.");
    }
  }

  function stop() {
    clearInterval(timer.current);
    if (rec.current && rec.current.state !== "inactive") rec.current.stop();
    setRecording(false);
  }

  if (value && !recording) {
    return (
      <div className="voice-ready">
        <span className="vr-icon">🎙️</span>
        <audio controls src={URL.createObjectURL(value)} />
        <button type="button" className="icon-btn" onClick={() => onChange(null)} aria-label={t("remove")}>✕</button>
      </div>
    );
  }
  return (
    <div className={`mic-wrap ${compact ? "compact" : ""}`}>
      <button type="button" className={`mic ${recording ? "on" : ""}`} onClick={recording ? stop : start}
        style={{ "--lvl": Math.min(1, level) }} aria-label={recording ? t("stop") : t("recordVoice")}>
        <span className="ring r1" /><span className="ring r2" />
        <svg viewBox="0 0 24 24" width="34" height="34" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          {recording ? <rect x="7" y="7" width="10" height="10" rx="2" fill="currentColor" /> :
            <path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3" />}
        </svg>
      </button>
      <p className="mic-label">{recording ? <><span className="rec-dot" /> {t("stop")} · {seconds}s</> : t("tapToSpeak")}</p>
      {error && <p className="hint error">{error}</p>}
    </div>
  );
}
