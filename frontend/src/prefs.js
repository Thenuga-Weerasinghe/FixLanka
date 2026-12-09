import { useEffect, useState } from "react";

// Device settings (no account needed): theme, text size, motion. Saved on this device only.
const KEY = "fixlanka_prefs";
const DEFAULTS = { theme: "light", textSize: "normal", reduceMotion: false };

export function getPrefs() {
  try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) || "{}") }; } catch { return { ...DEFAULTS }; }
}

const media = typeof window !== "undefined" && window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

export function applyPrefs(p = getPrefs()) {
  const root = document.documentElement;
  const dark = p.theme === "dark" || (p.theme === "auto" && media?.matches);
  root.dataset.theme = dark ? "dark" : "light";
  root.dataset.text = p.textSize;
  root.dataset.motion = p.reduceMotion ? "reduce" : "full";
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", dark ? "#17130f" : "#F6F1E7");
}
media?.addEventListener?.("change", () => applyPrefs());

export function setPref(key, value) {
  const p = { ...getPrefs(), [key]: value };
  try { localStorage.setItem(KEY, JSON.stringify(p)); } catch { /* ignore */ }
  applyPrefs(p);
  window.dispatchEvent(new Event("prefs-change"));
}

export function usePrefs() {
  const [p, setP] = useState(getPrefs);
  useEffect(() => {
    const on = () => setP(getPrefs());
    window.addEventListener("prefs-change", on);
    return () => window.removeEventListener("prefs-change", on);
  }, []);
  return p;
}
