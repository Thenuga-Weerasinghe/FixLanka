import { useEffect, useRef } from "react";
import L from "leaflet";
import { CATEGORY_ICON, statusColor } from "./bits.jsx";

export const TILE_URL = "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png";
export const TILE_ATTR = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> © <a href="https://carto.com/attributions">CARTO</a>';

function marker(t) {
  const color = statusColor(t);
  const pulse = t.status !== "fixed" ? "pulse" : "";
  return L.divIcon({
    className: "tmark",
    html: `<span class="tm ${pulse}" style="--mc:${color}"><b>${CATEGORY_ICON[t.category] || "•"}</b></span>`,
    iconSize: [34, 34], iconAnchor: [17, 17],
  });
}

// Dark map with a pulsing marker per ticket. Fits to the tickets unless a center is given.
export default function MapView({ tickets = [], center, zoom = 15, height = 260, onPick, interactive = true, you }) {
  const el = useRef(null);
  const map = useRef(null);
  const layer = useRef(null);

  useEffect(() => {
    map.current = L.map(el.current, {
      zoomControl: interactive, dragging: interactive, scrollWheelZoom: interactive, attributionControl: true,
    }).setView(center ? [center.lat, center.lng] : [6.9271, 79.8612], zoom);
    L.tileLayer(TILE_URL, { maxZoom: 20, subdomains: "abcd", attribution: TILE_ATTR }).addTo(map.current);
    layer.current = L.layerGroup().addTo(map.current);
    return () => map.current.remove();
  }, []); // eslint-disable-line

  useEffect(() => {
    layer.current.clearLayers();
    if (you) L.marker([you.lat, you.lng], { icon: L.divIcon({ className: "you", html: "<span></span>", iconSize: [18, 18] }) }).addTo(layer.current);
    tickets.forEach((t) => {
      const m = L.marker([t.lat, t.lng], { icon: marker(t) }).bindTooltip(t.title, { direction: "top", offset: [0, -14] });
      if (onPick) m.on("click", () => onPick(t));
      m.addTo(layer.current);
    });
    if (!center && tickets.length) {
      map.current.fitBounds(L.latLngBounds(tickets.map((t) => [t.lat, t.lng])).pad(0.2), { maxZoom: 16 });
    }
  }, [tickets, you]); // eslint-disable-line

  return <div ref={el} className="map" style={{ height }} />;
}
