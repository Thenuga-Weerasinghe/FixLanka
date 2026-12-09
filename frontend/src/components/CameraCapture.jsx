import { useEffect, useRef, useState } from "react";
import { useT } from "../i18n.js";

// Live camera preview using getUserMedia so both desktop webcams and mobile cameras work.
export default function CameraCapture({ onCapture, onClose }) {
  const t = useT();
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [facing, setFacing] = useState("environment");
  const [ready, setReady] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    let active = true;

    function stop() {
      streamRef.current?.getTracks().forEach((tr) => tr.stop());
      streamRef.current = null;
    }

    async function start() {
      setReady(false);
      setErr("");
      stop();
      if (!navigator.mediaDevices?.getUserMedia) {
        setErr("Camera API is not available in this browser or context (use localhost or HTTPS).");
        return;
      }
      try {
        let stream;
        try {
          stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: facing }, audio: false });
        } catch {
          stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        }
        if (!active) {
          stream.getTracks().forEach((tr) => tr.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
        setReady(true);
      } catch (e) {
        setErr(e?.message || "Could not access camera. Check browser permissions or choose a file instead.");
      }
    }

    start();
    return () => {
      active = false;
      stop();
    };
  }, [facing]);

  function snap() {
    const v = videoRef.current;
    if (!v || !v.videoWidth) return;
    const canvas = document.createElement("canvas");
    canvas.width = v.videoWidth;
    canvas.height = v.videoHeight;
    canvas.getContext("2d").drawImage(v, 0, 0);
    canvas.toBlob((blob) => {
      if (!blob) return;
      onCapture(new File([blob], `photo-${Date.now()}.jpg`, { type: "image/jpeg" }));
    }, "image/jpeg", 0.9);
  }

  return (
    <div className="camera-box stack">
      {err ? (
        <div className="err">{err}</div>
      ) : (
        <div className="camera-view">
          <video ref={videoRef} autoPlay playsInline muted />
        </div>
      )}
      <div className="row gap wrap">
        {!err && (
          <>
            <button type="button" className="btn primary" disabled={!ready} onClick={snap}>
              📸 {t("snapNow")}
            </button>
            <button type="button" className="btn ghost sm" onClick={() => setFacing((f) => (f === "environment" ? "user" : "environment"))}>
              🔄 {t("switchCam")}
            </button>
          </>
        )}
        <button type="button" className="btn ghost sm" onClick={onClose}>
          {t("cancel") || "Cancel"}
        </button>
      </div>
    </div>
  );
}
