import { useEffect, useState } from "react";
import reportPhoto from "../assets/reporting.webp";
import maintenancePhoto from "../assets/maintenance.webp";
import { api, media } from "../api.js";
import { useT } from "../i18n.js";
import MapView from "../components/MapView.jsx";
import { CATEGORIES, CatIcon, InkStamp, CategoryArt, CountUp, Icon, Skeleton, useTimeAgo } from "../components/bits.jsx";
import { go } from "../router.js";

const FEED_ICON = {
  created: "📝", merged: "🔗", metoo: "🙋", in_progress: "🛠️", verified: "✅", fix_rejected: "🚫", escalated: "📨", reopened: "↩️",
};

export default function Home() {
  const t = useT();
  const ago = useTimeAgo();
  const [stats, setStats] = useState(null);
  const [tickets, setTickets] = useState([]);

  useEffect(() => {
    const load = () => {
      api.stats().then(setStats).catch(() => {});
      api.allTickets().then(setTickets).catch(() => {});
    };
    load();
    const id = setInterval(load, 10000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => { if (!window.IntersectionObserver) return; const observer = new IntersectionObserver(entries => { entries.forEach(entry => { if (entry.isIntersecting) { entry.target.classList.add("v4-visible"); observer.unobserve(entry.target); } }); }, { threshold: .12 }); document.querySelectorAll(".home.bento > .panel, .home.bento > .portal-photo-grid, .home.bento > .integrity-card, .home.bento > .cta").forEach(el => observer.observe(el)); return () => observer.disconnect(); }, []);
  const tot = stats?.totals;
  return (
    <div className="home bento stack">
      <section className="hero">
        <p className="eyebrow">{t("hello")}</p>
        <h1 className="display">{t("tagline")}</h1>
      </section>

      <a className="cta" href="#/report">
        <div className="cta-icon"><Icon name="camera" size={30} /></div>
        <div className="cta-text">
          <strong>{t("reportProblem")}</strong>
          <span>{t("reportProblemSub")}</span>
        </div>
        <Icon name="arrow" size={22} className="cta-arrow" />
        <div className="cta-cats">{CATEGORIES.slice(0, 6).map((c) => <span key={c}><CatIcon c={c} /></span>)}<span className="more">{t("moreTypes")}</span></div>
      </a>

      <section className="panel pulse-panel">
        <div className="panel-head">
          <h2>{t("cityPulse")}</h2>
          <span className="live"><i />{t("live")}</span>
        </div>
        <div className="kpis">
          <div className="kpi ok"><b><CountUp value={tot?.fixed} /></b><span>{t("statFixed")}</span></div>
          <div className="kpi brand"><b><CountUp value={tot ? tot.open + tot.in_progress : null} /></b><span>{t("statOpen")}</span></div>
          <div className="kpi info"><b>{tot?.avg_fix_hours != null ? <><CountUp value={tot.avg_fix_hours} decimals={0} /><small>{t("hoursShort")}</small></> : "–"}</b><span>{t("statAvg")}</span></div>
          <div className="kpi bad"><b><CountUp value={tot?.fake_fixes_caught} /></b><span>{t("statFake")}</span></div>
        </div>
        <div className="mini-map" onClick={() => go("/nearby")} role="button">
          <MapView tickets={tickets} height={190} interactive={false} />
          <span className="map-cta">🗺️ {t("seeMap")} →</span>
        </div>
      </section>

      <section className="portal-photo-grid" aria-label={t("howItWorks")}>
        {[["#/report", reportPhoto, "reportProblem", "reportProblemSub"], ["#/nearby", maintenancePhoto, "seeMap", "cityPulse"]].map(([url, photo, title, sub]) => <a key={url} href={url} className="portal-photo-card"><img src={photo} alt="" loading="lazy"/><span className="portal-photo-copy"><strong>{t(title)}</strong><small>{t(sub)}</small><span className="portal-photo-arrow"><Icon name="arrow" size={20}/></span></span></a>)}
      </section>
      {stats?.recent_fixed?.length > 0 && (
        <section className="bento-fixed">
          <div className="section-head"><h2>{t("recentlyFixed")}</h2></div>
          <div className="hscroll">
            {stats.recent_fixed.map((tk) => (
              <a key={tk.id} className="fixed-card" href={`#/ticket/${tk.code}`}>
                {tk.before_photo_url && tk.after_photo_url ? (
                  <div className="split-thumb">
                    <img src={media(tk.before_photo_url)} alt="" /><img src={media(tk.after_photo_url)} alt="" />
                  </div>
                ) : <CategoryArt category={tk.category} fixed />}
                <InkStamp>AI<br />{t("verified")}<br />✓</InkStamp>
                <div className="fc-body"><strong>{tk.title}</strong><span>{ago(tk.fixed_at)}</span></div>
              </a>
            ))}
          </div>
        </section>
      )}

      <a className="integrity-card" href="#/integrity">
        <div className="ic-shield"><Icon name="shield" size={28} /></div>
        <div><strong>{t("reportMisconduct")}</strong><span>{t("reportMisconductSub")}</span></div>
        <Icon name="arrow" size={20} />
      </a>

      <section className="panel bento-feed">
        <div className="panel-head"><h2>{t("liveActivity")}</h2><span className="live"><i />{t("live")}</span></div>
        {!stats ? <><Skeleton h={46} /><Skeleton h={46} /><Skeleton h={46} /></> :
          stats.feed.length === 0 ? <p className="muted">{t("emptyCity")}</p> : (
            <ul className="feed">
              {stats.feed.slice(0, 8).map((f, i) => (
                <li key={i} onClick={() => go(`/ticket/${f.code}`)} className={`f-${f.type}`}>
                  <span className="f-ic">{FEED_ICON[f.type] || "•"}</span>
                  <div><strong>{t(`feed_${f.type}`)}</strong><span><CatIcon c={f.category} /> {f.title}</span></div>
                  <time>{ago(f.at)}</time>
                </li>
              ))}
            </ul>
          )}
      </section>

      <div className="emergency-strip">
        <span>🚨 {t("emergency")}</span>
        <div>{["119", "110", "1990", "117"].map((n) => <a key={n} href={`tel:${n}`}>{n}</a>)}</div>
      </div>

      <p className="staff-links">
        <a href="#/city">📊 {t("transparency")}</a>
      </p>
    </div>
  );
}
