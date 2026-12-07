import { useEffect, useMemo, useState } from "react";
import { DEMO_LOCATION, api } from "../api.js";
import { useT } from "../i18n.js";
import MapView from "../components/MapView.jsx";
import TicketCard from "../components/TicketCard.jsx";
import { CATEGORIES, CATEGORY_ICON, Skeleton } from "../components/bits.jsx";
import { go } from "../router.js";

// Citizen: full-screen dark map of the whole city with filters and a list sheet.
export default function Nearby() {
  const t = useT();
  const [items, setItems] = useState(null);
  const [cat, setCat] = useState("");
  const [status, setStatus] = useState("");
  const [you, setYou] = useState(null);

  useEffect(() => {
    const load = () => api.allTickets().then(setItems).catch(() => setItems([]));
    load();
    const id = setInterval(load, 10000);
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition((p) => setYou({ lat: p.coords.latitude, lng: p.coords.longitude }), () => {}, { timeout: 6000 });
    }
    return () => clearInterval(id);
  }, []);

  const shown = useMemo(() => (items || []).filter((x) =>
    (!cat || x.category === cat) && (!status || (status === "open" ? x.status !== "fixed" : x.status === "fixed"))), [items, cat, status]);

  return (
    <div className="map-page">
      <div className="map-full">
        <MapView tickets={shown} you={you} height="100%" onPick={(tk) => go(`/ticket/${tk.code}`)}
          center={items && items.length === 0 ? DEMO_LOCATION : undefined} />
        <div className="map-filters">
          <button className={`chip ${!cat ? "on" : ""}`} onClick={() => setCat("")}>{t("all")}</button>
          {CATEGORIES.map((c) => (
            <button key={c} className={`chip ${cat === c ? "on" : ""}`} onClick={() => setCat(cat === c ? "" : c)}>{CATEGORY_ICON[c]} {t(`cat_${c}`)}</button>
          ))}
        </div>
        <div className="map-legend">
          <button className={`lg ${status === "open" ? "on" : ""}`} onClick={() => setStatus(status === "open" ? "" : "open")}><i className="o" />{t("statOpen")}</button>
          <button className={`lg ${status === "fixed" ? "on" : ""}`} onClick={() => setStatus(status === "fixed" ? "" : "fixed")}><i className="f" />{t("fixed")}</button>
          <span className="lg"><i className="d" />{t("overdue")}</span>
        </div>
      </div>
      <div className="sheet">
        <div className="sheet-grip" />
        <h2>{t("nearby")} <span className="muted">· {shown.length}</span></h2>
        {!items ? <><Skeleton h={80} /><Skeleton h={80} /></> : shown.length === 0 ? <p className="muted">{t("emptyCity")}</p> :
          shown.map((tk) => <TicketCard key={tk.id} ticket={tk} compact onOpen={() => go(`/ticket/${tk.code}`)} />)}
      </div>
    </div>
  );
}
