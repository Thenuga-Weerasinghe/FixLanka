import { useEffect, useState } from "react";
import { api, media } from "../api.js";
import { useT } from "../i18n.js";
import MapView from "../components/MapView.jsx";
import { CATEGORY_COLOR, CATEGORY_ICON, CountUp, ErrorBox, Icon, Spinner, fmtDate } from "../components/bits.jsx";

const MEDAL = ["🥇", "🥈", "🥉"];

// #/city = public transparency dashboard. #/admin = the same plus escalations, sample data and
// the investigators' Integrity list.
export default function Admin({ publicView = false }) {
  const t = useT();
  const [stats, setStats] = useState(null);
  const [board, setBoard] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [cases, setCases] = useState(null);
  const [useAgent, setUseAgent] = useState(false);
  const [esc, setEsc] = useState(null);
  const [busy, setBusy] = useState("");
  const [armed, setArmed] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState(null);

  const load = () => {
    api.stats().then(setStats).catch(setError);
    api.scoreboard().then(setBoard).catch(setError);
    api.allTickets().then(setTickets).catch(() => {});
    if (!publicView) api.integrityCases().then(setCases).catch(setError);
  };
  useEffect(() => { load(); const id = setInterval(load, 10000); return () => clearInterval(id); }, [publicView]); // eslint-disable-line

  async function doit(name, fn, after) {
    setBusy(name); setError(null); setMsg("");
    try { const r = await fn(); if (after) after(r); load(); } catch (e) { setError(e); } finally { setBusy(""); }
  }

  const tot = stats?.totals;
  const maxCat = Math.max(1, ...(stats?.by_category || []).map((c) => c.total));

  return (
    <div className="admin stack">
      <div className="row between wrap gap">
        <div>
          <span className="eyebrow">{publicView ? "Open data · updated live" : "Supervisor & admin"}</span>
          <h1>📊 {t("transparency")}</h1>
        </div>
        {publicView ? <a className="btn ghost" href="#/">← Citizen app</a> : <a className="btn ghost" href="#/city">Public view ↗</a>}
      </div>
      <ErrorBox error={error} />

      <div className="kpis big">
        <div className="kpi"><b><CountUp value={tot?.tickets} /></b><span>Problems reported</span></div>
        <div className="kpi ok"><b><CountUp value={tot?.fixed} /></b><span>Fixed & AI-verified</span></div>
        <div className="kpi info"><b>{tot?.avg_fix_hours != null ? <><CountUp value={tot.avg_fix_hours} /><small>h</small></> : "–"}</b><span>Average time to fix</span></div>
        <div className="kpi bad"><b><CountUp value={tot?.overdue} /></b><span>Overdue now</span></div>
        <div className="kpi violet"><b><CountUp value={tot?.fake_fixes_caught} /></b><span>Fake fixes caught</span></div>
        <div className="kpi brand"><b><CountUp value={tot?.reports} /></b><span>Citizen reports</span></div>
      </div>

      <div className="grid-2">
        <section className="panel">
          <h2>🗺️ Every problem on the map</h2>
          <MapView tickets={tickets} height={320} onPick={(tk) => { window.location.hash = `/ticket/${tk.code}`; }} />
        </section>
        <section className="panel">
          <h2>By category</h2>
          {!stats ? <Spinner /> : stats.by_category.length === 0 ? <p className="muted">No data yet.</p> : (
            <ul className="bars">
              {stats.by_category.map((c) => (
                <li key={c.category}>
                  <span className="bar-label">{CATEGORY_ICON[c.category]} {t(`cat_${c.category}`)}</span>
                  <span className="bar-track">
                    <span className="bar fixed" style={{ width: `${(c.fixed / maxCat) * 100}%`, background: CATEGORY_COLOR[c.category] }} />
                    <span className="bar open" style={{ width: `${(c.open / maxCat) * 100}%`, borderColor: CATEGORY_COLOR[c.category] }} />
                  </span>
                  <span className="bar-num">{c.fixed}/{c.total}</span>
                </li>
              ))}
            </ul>
          )}
          <p className="hint">Solid = fixed and verified · outline = still open</p>
        </section>
      </div>

      <section className="panel">
        <h2>🏆 Which office fixes fastest?</h2>
        {!board ? <Spinner /> : (
          <ul className="leader">
            {board.map((r, i) => (
              <li key={r.office}>
                <span className="medal">{r.fix_rate != null ? MEDAL[i] || `#${i + 1}` : "–"}</span>
                <div className="lead-main">
                  <div><strong>{r.office}</strong><div className="muted xs">{r.total} tickets · {r.escalated} escalated</div></div>
                  <div className="lead-bar"><span style={{ width: `${Math.round((r.fix_rate || 0) * 100)}%` }} /></div>
                </div>
                <div className="lead-stats">
                  <b>{r.fix_rate == null ? "–" : `${Math.round(r.fix_rate * 100)}%`}</b><span>fixed</span>
                  <b>{r.avg_days_to_fix ?? "–"}</b><span>days avg</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {!publicView && (
        <>
          <div className="grid-2">
            <section className="panel">
              <h2>📨 Escalate overdue tickets</h2>
              <p className="muted">Finds tickets past their deadline and writes a formal letter to the office supervisor.</p>
              <label className="toggle"><input type="checkbox" checked={useAgent} onChange={(e) => setUseAgent(e.target.checked)} /><span /> Run as a <b>Google ADK agent</b> (needs a Gemini key)</label>
              <button className="btn primary" disabled={!!busy} onClick={() => doit("esc", () => api.runEscalations(useAgent), setEsc)}>
                {busy === "esc" ? "Escalating…" : "Run escalation check"}
              </button>
            </section>
            <section className="panel">
              <h2>🧪 Demo data</h2>
              <p className="muted">Fill the map and dashboard with 12 sample problems around the demo area (marked "sample data" in their timelines). Create the tickets you show live with real photos.</p>
              <div className="row gap wrap">
                <button className="btn ghost" disabled={!!busy} onClick={() => doit("seed", api.seedDemo, (r) => setMsg(`Added ${r.added} sample tickets.`))}>+ Add sample city data</button>
                <button className={`btn ${armed ? "danger" : "ghost"}`} disabled={!!busy}
                  onClick={() => (armed ? doit("reset", api.resetDemo, () => { setArmed(false); setMsg("Everything deleted."); }) : setArmed(true))}>
                  {armed ? "Click again to delete EVERYTHING" : "Reset all data"}
                </button>
                {armed && <button className="link" onClick={() => setArmed(false)}>cancel</button>}
              </div>
              {msg && <p className="ok-text">{msg}</p>}
            </section>
          </div>

          {esc && (
            <section className="panel">
              {esc.mode === "adk_agent" ? <div className="alert info"><b>🤖 ADK agent:</b> {esc.summary || "(no summary)"}</div>
                : esc.escalated.length === 0 ? <div className="alert info">Nothing is overdue right now. Tip: on the Officer dashboard use "Demo: fast-forward".</div>
                  : esc.escalated.map((l) => (
                    <article key={l.code} className="letter-card">
                      <div className="row between"><strong>✉️ {l.subject}</strong><a href={media(l.letter_url)} target="_blank" rel="noreferrer">open ↗</a></div>
                      <pre className="letter-body">{l.body_en}</pre>
                      {l.body_si && !l.body_si.startsWith("(") && <pre className="letter-body" lang="si">{l.body_si}</pre>}
                    </article>
                  ))}
            </section>
          )}

          <section className="panel">
            <div className="row between wrap gap"><h2><Icon name="shield" size={18} /> Integrity cases <span className="muted xs">(investigators only, never public)</span></h2><a className="btn violet sm" href="#/investigator">Open investigator view →</a></div>
            <p className="muted">"Same badge" counts separate complaints naming the same badge number: a pattern to look into, not proof.</p>
            {!cases ? <Spinner /> : cases.length === 0 ? <p className="muted">No complaints yet.</p> : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Case</th><th>To</th><th>Kind</th><th>Badge</th><th>Place</th><th>Same badge</th><th>Status</th><th>Contact</th></tr></thead>
                  <tbody>
                    {cases.map((c) => (
                      <tr key={c.case_code}>
                        <td className="mono">{c.case_code}<br /><span className="muted xs">{fmtDate(c.created_at)}</span></td>
                        <td>{c.body === "npc" ? "NPC" : "CIABOC"}</td>
                        <td>{c.facts.kind}</td>
                        <td className="mono">{c.facts.badge_number || "–"}</td>
                        <td>{c.facts.place || "–"}</td>
                        <td>{c.same_badge_reports > 1 ? <span className="pill warn">{c.same_badge_reports} reports</span> : c.same_badge_reports}</td>
                        <td>{c.status}{c.urgent && " ⏰"}</td>
                        <td>{c.contact || (c.anonymity === "anonymous" ? "anonymous" : "–")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
