import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { DEMO_LOCATION } from "../api.js";
import { useT } from "../i18n.js";
import { TILE_ATTR, TILE_URL } from "./MapView.jsx";

const pin = L.divIcon({ className: "map-pin", html: "<span></span>", iconSize: [28, 28], iconAnchor: [14, 28] });

// Map with a draggable pin. Starts at the phone's GPS when allowed, otherwise the demo area.
export default function LocationPicker({ value, onChange, height = 220 }) {
  const t = useT();
  const el = useRef(null);
  const map = useRef(null);
  const marker = useRef(null);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    const start = value || DEMO_LOCATION;
    map.current = L.map(el.current, { zoomControl: true }).setView([start.lat, start.lng], 17);
    L.tileLayer(TILE_URL, { maxZoom: 20, subdomains: "abcd", attribution: TILE_ATTR }).addTo(map.current);
    marker.current = L.marker([start.lat, start.lng], { draggable: true, icon: pin }).addTo(map.current);
    marker.current.on("dragend", () => {
      const p = marker.current.getLatLng();
      onChange({ lat: +p.lat.toFixed(6), lng: +p.lng.toFixed(6) });
    });
    map.current.on("click", (e) => {
      marker.current.setLatLng(e.latlng);
      onChange({ lat: +e.latlng.lat.toFixed(6), lng: +e.latlng.lng.toFixed(6) });
    });
    if (!value) { onChange(start); locate(); }
    return () => map.current.remove();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function move(p) {
    marker.current.setLatLng([p.lat, p.lng]);
    map.current.setView([p.lat, p.lng], 17);
    onChange(p);
  }

  function locate() {
    if (!navigator.geolocation) { setMsg("GPS not available, using the demo area."); return; }
    setMsg("");
    navigator.geolocation.getCurrentPosition(
      (pos) => move({ lat: +pos.coords.latitude.toFixed(6), lng: +pos.coords.longitude.toFixed(6) }),
      () => setMsg("Couldn't get GPS (allow location, or use https). Drag the pin instead."),
      { enableHighAccuracy: true, timeout: 8000 },
    );
  }

  return (
    <div className="location">
      <div ref={el} className="map" style={{ height }} />
      <div className="row gap wrap loc-actions">
        <button type="button" className="btn ghost sm" onClick={locate}>📍 {t("useMyLocation")}</button>
        <button type="button" className="btn ghost sm" onClick={() => move(DEMO_LOCATION)}>🎯 Demo area</button>
      </div>
      <p className="hint">{msg ? <span className="error">{msg}</span> : t("dragPin")}{value && <span className="mono"> · {value.lat.toFixed(5)}, {value.lng.toFixed(5)}</span>}</p>
    </div>
  );
}
