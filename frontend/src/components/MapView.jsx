import { useEffect, useRef } from "react";
import L from "leaflet";
import { catSvg, statusColor } from "./bits.jsx";

// OpenStreetMap tiles: no API key needed (CARTO now requires one). Toned to "paper" in CSS.
export const TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
export const TILE_ATTR = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

function marker(t) {
  const color = statusColor(t);
  const pulse = t.status !== "fixed" ? "pulse" : "";
  return L.divIcon({
    className: "tmark",
    html: `<span class="tm ${pulse}" style="--mc:${color}">${catSvg(t.category)}</span>`,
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
    L.tileLayer(TILE_URL, { maxZoom: 19, attribution: TILE_ATTR }).addTo(map.current);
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
