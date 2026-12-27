import { useState } from "react";
import { PageCard, StatTile } from "./PageCard";

const columns = ["sessions", "trades", "wins", "losses", "net", "drawdown", "expectancy", "profit_factor", "double_cost_net"] as const;
type Observation = {rsi?: number; prior_rsi?: number; cost_pct?: number; prior_min_units?: number; strike?: number; buy?: number; debit_reserve?: number; reason?: string; planned_risk?: number; quantity?: number; realized_r?: number;session_date: string; status: string; side?: string; regime?: {trend: string; volatility?: string}; net_inr?: number};
type Scores = Partial<Record<typeof columns[number] | "filtered" | "risk_rejected" | "net_r" | "budget_breaches", number | null>>;
type Row = { control?: string;  paired?: Scores; baseline?: Scores; observations?: Observation[]; strategy: string; unresolved: string[]; common: Partial<Record<typeof columns[number], number | null>> };
type Report = {
  study?: "band_2025" | "rsi_early_2025";
  diagnostics?: Record<"trend" | "volatility" | "days_to_expiry" | "expiry" | "month",
    Record<string, Record<"trades" | "wins" | "net" | "stress_150" | "stress_200" | "sessions", number>>>;
  filters?: {period: string; max_cost_pct: number; minimum_volume_multiple: number; prior_bars: number};
  risk?: {capital: number; risk_pct: number; weekly?: boolean; debit_cap?: boolean}; purpose: string; sessions: number; excluded: string[]; leaderboard: Row[];
  quality?: {option_bars: number; missing_option_bars: number; zero_volume_bars: number; contracts: number}[];
  models?: {walk_forward_n: number; brier: {prior: number | null; logistic: number | null}};
};
const format = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

export function parseReport(text: string): Report {
  const data = JSON.parse(text);
  const extension = data?.study === "rsi_early_2025";
  const band = data?.study === "band_2025" || extension;
  if (extension) {
    for (const key of ["trend","volatility","days_to_expiry","expiry","month"]) {
      const groups = data.diagnostics?.[key];
      if (!groups || typeof groups !== "object" || !Object.values(groups).every(v =>
        v && typeof v === "object" && ["trades","wins","net","stress_150","stress_200","sessions"]
          .every(k => Number.isFinite((v as Record<string,number>)[k])))) throw new Error("Invalid RSI summary");
    }
  }
  if (band && (!data.risk?.weekly || !data.risk.debit_cap || data.risk.risk_pct !== 5 ||
      !Array.isArray(data.leaderboard) || !data.leaderboard.every((row: Row) =>
        /^nifty_band_reentry_(base|regime|volatility|rsi|combined)$/.test(row.strategy) &&
        row.control === "nifty_band_reentry_base") ||
      !data.leaderboard.some((r: Row) => r.strategy === (extension ? "nifty_band_reentry_rsi" : "nifty_band_reentry_combined")))) throw new Error("Invalid band study");
  if (data?.purpose !== "RESEARCH_ONLY" || data.decision !== "NO_TRADE" ||
      data.qualification !== "NO QUALIFIED STRATEGY" || !Number.isInteger(data.sessions) || data.sessions < 0
      || !Array.isArray(data.excluded) || data.excluded.length > data.sessions || !data.excluded.every((d: unknown) => typeof d === "string")
      || !Array.isArray(data.leaderboard) || !data.leaderboard.length
      || new Set(data.leaderboard.map((r: Row) => r.strategy)).size !== data.leaderboard.length
      || (data.risk && !data.leaderboard.some((r: Row) => r.strategy === (band ? "nifty_band_reentry_base" : "nifty_opening_range")))
      || !data.leaderboard.every((row: Row) => (band || /^nifty_(opening_range[a-z_]*|ema_cross|failed_breakout|premium_breakout|channel|pullback|band_reentry)(_filtered)?$/.test(row?.strategy))
        && typeof row.strategy === "string" && Array.isArray(row.unresolved)
        && row.common?.sessions === data.sessions - data.excluded.length
        && columns.every(k => row.common[k] == null || Number.isFinite(row.common[k])))) {
    throw new Error("Choose a Strategy Lab competition JSON report.");
  }
  if (data.risk && (!Number.isFinite(data.risk.capital) || data.risk.capital <= 0 ||
      !Number.isFinite(data.risk.risk_pct) || data.risk.risk_pct < 1 || data.risk.risk_pct > (data.risk.weekly === true ? 5 : 2))) throw new Error("Invalid risk");
  if (data.filters && (!data.risk?.debit_cap || !["jan-mar","apr-may","jan-may"].includes(data.filters.period) ||
      ![data.filters.max_cost_pct, data.filters.prior_bars, data.filters.minimum_volume_multiple].every(Number.isFinite)))
    throw new Error("Invalid filters");
  for (const row of data.leaderboard) {
    if (data.filters && (row.control !== row.strategy.replace(/_filtered$/, "") ||
        !data.leaderboard.some((r: Row) => r.strategy === row.control) ||
        !data.leaderboard.some((r: Row) => r.strategy === row.control + "_filtered"))) throw new Error("Missing pair");
    if (data.risk && (!row.paired || !row.baseline || !Number.isInteger(row.paired.sessions) ||
        row.paired.sessions !== row.baseline.sessions ||
        ![...columns, "net_r", "budget_breaches", "risk_rejected", "filtered"].every(k =>
          [row.paired[k], row.baseline[k]].every(v => v == null || Number.isFinite(v))))) throw new Error("Invalid pair");
    if (row.observations !== undefined && (!Array.isArray(row.observations) ||
        !row.observations.every((r: Observation) => typeof r.session_date === "string" &&
          /^\d{4}-\d{2}-\d{2}$/.test(r.session_date) && typeof r.status === "string" &&
          (r.reason == null || typeof r.reason === "string") &&
          [r.rsi, r.prior_rsi, r.cost_pct, r.prior_min_units, r.planned_risk, r.quantity, r.realized_r, r.strike, r.buy, r.debit_reserve].every(v => v == null || Number.isFinite(v)) &&
          (r.side == null || typeof r.side === "string") &&
          (r.regime == null || (typeof r.regime.trend === "string" && (r.regime.volatility == null || typeof r.regime.volatility === "string"))) &&
          (r.net_inr == null || Number.isFinite(r.net_inr))))) throw new Error("Invalid session");
  }
  if (data.quality !== undefined && (!Array.isArray(data.quality) ||
      !data.quality.every((q: Record<string, number>) =>
        ["contracts", "option_bars", "missing_option_bars", "zero_volume_bars"].every(k =>
          Number.isInteger(q[k]) && q[k] >= 0)))) throw new Error("Invalid coverage");
  if (data.models && (!Number.isInteger(data.models.walk_forward_n) || !data.models.brier ||
      ![data.models.brier.prior, data.models.brier.logistic].every(v => v == null || Number.isFinite(v)))) {
    throw new Error("Invalid model scores.");
  }
  return data;
}

export function ResearchComparison({initialReport}: {initialReport?: Report} = {}) {
  const [report, setReport] = useState<Report | undefined>(initialReport);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const rows = report?.leaderboard.filter(row => !filter || row.strategy === filter) ?? [];
  const allSessions = rows.flatMap(row => (row.observations ?? [])
    .map(r => ({...r, strategy: row.strategy, excluded: report!.risk && !report!.study ? row.unresolved.includes(r.session_date) ||
      report!.leaderboard.some(b => (report!.filters ? b.control === row.control :
        b.strategy === "nifty_opening_range") && b.unresolved.includes(r.session_date))
      : report!.excluded.includes(r.session_date)})));
  const sessions = allSessions.filter(r => (!start || r.session_date >= start) && (!end || r.session_date <= end));
  const scores = (row: Row) => report?.risk ? row.paired! : row.common;
  const noFills = report?.risk && rows.length > 0 && rows.every(row => row.paired?.trades === 0);
  const label = (name: string) => name.replace(/^nifty_opening_range_filtered$/, "Baseline filtered").replace(/^nifty_opening_range|^nifty_/, "").replace(/_/g, " ").trim() || "Baseline";
  const csv = [["strategy", ...columns, "unresolved", "capital", "risk_pct", "paired_baseline_net", "net_r", "budget_breaches", "risk_rejected", "filtered"], ...rows.map(row =>
    [row.strategy, ...columns.map(k => scores(row)[k]), row.unresolved.length, report?.risk?.capital,
      report?.risk?.risk_pct, row.baseline?.net, row.paired?.net_r, row.paired?.budget_breaches, row.paired?.risk_rejected, row.paired?.filtered])]
    .map(parts => parts.join(",")).join("\n");
  const selected = rows.find(row => row.strategy === (report?.study === "rsi_early_2025" ? "nifty_band_reentry_rsi" : report?.study ? "nifty_band_reentry_combined" : report?.filters ? "nifty_opening_range_filtered" : "nifty_opening_range")) ?? rows[0];
  const stats = selected && scores(selected);
  return <>
    {stats && <div className="stat-grid" aria-label="Backtest summary">
      <StatTile label="Research only · preset" value={label(selected.strategy)}
        hint={String(stats.sessions ?? "—") + " comparison dates"} />
      <StatTile label="Trades" value={stats.trades ?? "—"} />
      <StatTile label="Win rate" value={stats.trades && stats.wins != null
        ? format.format(100 * stats.wins / stats.trades) + "%" : "—"} />
      <StatTile label="Net P&L after costs" value={stats.trades && stats.net != null
        ? stats.net.toLocaleString("en-IN", {style:"currency", currency:"INR"}) : "—"} />
    </div>}
    <PageCard title="Options backtest comparison · Preset summary" accent="#38bdf8">
    <div className="strategy-input-controls">
      <label>Open a local competition report
        <input type="file" accept=".json" onChange={async event => {
          const file = event.target.files?.[0];
          if (!file) return;
          setFilter(""); setStart(""); setEnd("");
          setReport(undefined);
          setError("");
          try { setReport(parseReport(await file.text())); }
          catch { setError("Choose a valid Strategy Lab competition JSON report."); }
        }} />
      </label>
      {report && <label>Strategy<select value={filter} onChange={e => setFilter(e.target.value)}>
        <option value="">All presets</option>
        {report.leaderboard.map(r => <option key={r.strategy} value={r.strategy}>{r.strategy.replace(/_/g, " ")}</option>)}
      </select></label>}
    </div>
    {error && <p role="alert">{error}</p>}
    {report && <>
      <p>Research only · {report.sessions} sessions · No qualified strategy</p>
      {report.study === "rsi_early_2025" && <p>January–August 2025 · 75 units per lot · Both rows use cost and volume screens.
        RSI must rise from 40 or lower for calls or fall from 60 or higher for puts. Regimes describe conditions at the signal.</p>}
      {report.study === "band_2025" && <p>September–December 2025 · Bollinger reentry · 75 units per lot.
        All rows retain the cost and volume checks. Combined requires a sideways or weak trend,
        a 14-period RSI reversal from ≤40 for calls or ≥60 for puts, and normal realized volatility.</p>}
      {report.filters && <p>Filtered entries · {report.filters.period === "jan-may" ? "January–May" : report.filters.period === "jan-mar" ? "January–March" : "April–May"} 2026 ·
        Estimated round-trip cost ≤ {report.filters.max_cost_pct}% of premium · Each of the last {report.filters.prior_bars} closed bars traded at least {report.filters.minimum_volume_multiple}× the order quantity. Volume is a liquidity proxy.</p>}
      {report.risk?.weekly && <p>Weekly NIFTY options · Historical simulation only · Nearest affordable strike from ATM outwards · Daily capital reset</p>}
      {report.risk && <p>Fixed capital ₹{format.format(report.risk.capital)} · {report.risk.risk_pct}% planned risk.
        Budget per trade <strong>₹{format.format(report.risk.capital * report.risk.risk_pct / 100)}</strong>.{" "}
        {report.risk.debit_cap === true ? "Full premium plus estimated fees must fit this limit." : "A queued exit can exceed this amount."}</p>}
      {report.filters && <p>Each filtered row is paired with its own unfiltered entry rule. A dash means no filled trades.
        Inspect sessions for cost and volume exclusions.</p>}
      {noFills ? <section aria-label="Backtest diagnostics">
        <strong role="status">No trades filled on the paired dates.</strong>
        <p>Risk skips mean even one lot did not fit the sizing rules. Filtered entries failed one or more strategy or execution checks. Unresolved dates lack the contract or market data needed to verify a fill. No signal means the entry rule did not trigger.</p>
        <div className="table-scroll"><table className="data-table">
          <thead><tr><th>Preset</th><th>Paired dates</th><th>Risk skips</th>{(report.filters || report.study) && <th>Filtered out</th>}<th>No signal</th><th>No fill</th><th>Unresolved for preset</th><th>Excluded by comparison only</th></tr></thead>
          <tbody>{rows.map(row => {
            const paired = allSessions.filter(s => s.strategy === row.strategy && !s.excluded);
            return <tr key={row.strategy}><td>{label(row.strategy)}</td><td>{row.paired?.sessions}</td>
              <td>{row.paired?.risk_rejected}</td>{(report.filters || report.study) && <td>{row.paired?.filtered}</td>}
              <td>{row.observations ? paired.filter(s => s.status === "NO_SIGNAL").length : "—"}</td>
              <td>{row.observations ? paired.filter(s => s.status === "NO_FILL").length : "—"}</td>
              <td>{row.unresolved.length}</td><td>{report.sessions - row.unresolved.length - row.paired!.sessions!}</td></tr>;
          })}</tbody>
        </table></div>
      </section> : <>
      <div className="table-scroll"><table className="data-table">
        <thead><tr><th>Preset</th><th>Sessions</th><th>Trades</th><th>Wins</th><th>Losses</th><th>Net ₹</th><th>Drawdown ₹</th>
          <th>Average ₹</th><th>Profit factor</th><th>Double costs ₹</th><th>Unresolved dates overall</th>{report.risk && <><th>Paired baseline ₹</th><th>Total R</th><th>Risk skips</th>{(report.filters || report.study) && <th>Filtered out</th>}<th>Budget breaches</th></>}</tr></thead>
        <tbody>{rows.map(row => <tr key={row.strategy}>
          <td>{label(row.strategy)}</td>
          {columns.map(k => <td key={k}>{scores(row)[k] == null || (!scores(row).trades && !["sessions","trades","wins","losses"].includes(k)) ? "—" : format.format(scores(row)[k]!)}</td>)}
          <td>{row.unresolved.length}</td>{report.risk && <><td>{row.baseline?.net ?? "—"}</td>
            <td>{row.paired?.net_r ?? "—"}</td><td>{row.paired?.risk_rejected}</td>{(report.filters || report.study) && <td>{row.paired?.filtered}</td>}<td>{row.paired?.budget_breaches}</td></>}
        </tr>)}</tbody>
      </table></div>
      </>}
      {report.risk && !report.filters && <p>Paired dates are sessions with known outcomes for both the preset and {report.filters ? "its own unfiltered rule" : "baseline"}, including skips. Compare within each row only.</p>}
      {report.quality && <p>Archive coverage · {report.quality.reduce((s,q) => s+q.contracts,0)} contract sessions · {report.quality.reduce((s,q) => s+q.option_bars,0)} bars · {report.quality.reduce((s,q) => s+q.missing_option_bars,0)} missing within saved contracts · {report.quality.reduce((s,q) => s+q.zero_volume_bars,0)} zero volume</p>}
      {report.study === "rsi_early_2025" && report.diagnostics && selected.strategy === "nifty_band_reentry_rsi" &&
        <details open><summary>RSI results by regime, expiry and cost</summary>
          <p>Same fills with scaled fees and slippage. Each table covers the same sample. A dash means no trades.</p>
          {(["days_to_expiry","volatility","trend","month","expiry"] as const).map(key =>
            <details key={key} open={key === "days_to_expiry"}><summary>{key.replace(/_/g," ")}</summary>
              <div className="table-scroll"><table className="data-table">
                <thead><tr><th>Group</th><th>Dates</th><th>Trades</th><th>Wins</th><th>Net ₹</th><th>1.5× ₹</th><th>2× ₹</th></tr></thead>
                <tbody>{Object.entries(report.diagnostics![key]).map(([group, v]) =>
                  <tr key={group}><td>{group}</td><td>{v.sessions}</td><td>{v.trades}</td><td>{v.wins}</td>
                    {[v.net, v.stress_150, v.stress_200].map((n,i) => <td key={i}>{v.trades ? format.format(n) : "—"}</td>)}</tr>)}</tbody>
              </table></div></details>)}
        </details>}
      {rows.some(r => r.observations) && <details><summary>Inspect backtest sessions</summary>
        <p>Date filters apply to the session list and JSON export only. Regimes are rule estimates.</p>
        <div className="strategy-input-controls">
          <label>From<input type="date" value={start} onChange={e => setStart(e.target.value)}/></label>
          <label>Through<input type="date" value={end} onChange={e => setEnd(e.target.value)}/></label>
        </div>
        {start && end && start > end ? <p role="alert">End date precedes start date.</p> : <>
          <div className="table-scroll"><table className="data-table">
            <thead><tr><th>Date</th><th>Preset</th><th>Status</th>{report.filters && <><th>Cost %</th><th>Min prior units</th></>}<th>Included</th><th>Units</th>{report.risk?.weekly && <><th>Strike</th><th>Buy ₹</th><th>Debit + fee reserve ₹</th></>}<th>Planned loss ₹</th><th>R</th><th>Side</th><th>Trend</th>{report.study && <><th>Prior RSI</th><th>RSI</th><th>Volatility</th></>}<th>Net ₹</th></tr></thead>
            <tbody>{sessions.map(r => <tr key={r.strategy + r.session_date}>
              <td>{r.session_date}</td><td>{r.strategy.replace(/_/g, " ")}</td><td>{r.reason ?? r.status}</td>{report.filters && <><td>{r.cost_pct ?? "—"}</td><td>{r.prior_min_units ?? "—"}</td></>}
              <td>{r.excluded ? "No" : "Yes"}</td><td>{r.quantity ?? "—"}</td>{report.risk?.weekly && <><td>{r.strike ?? "—"}</td><td>{r.buy ?? "—"}</td><td>{r.debit_reserve ?? "—"}</td></>}<td>{r.planned_risk ?? "—"}</td><td>{r.realized_r ?? "—"}</td><td>{r.side ?? "—"}</td><td>{r.regime?.trend ?? "—"}</td>{report.study && <><td>{r.prior_rsi ?? "—"}</td><td>{r.rsi ?? "—"}</td><td>{r.regime?.volatility ?? "—"}</td></>}
              <td>{r.net_inr == null ? "—" : format.format(r.net_inr)}</td>
            </tr>)}</tbody>
          </table></div>
          <a download="backtest-sessions.json" href={"data:application/json;charset=utf-8," +
            encodeURIComponent(JSON.stringify({purpose: "RESEARCH_ONLY", sessions}))}>Export filtered sessions JSON</a>
        </>}
      </details>}
      <details><summary>All presets together · {report.sessions - report.excluded.length} of {report.sessions} shared dates · View excluded dates</summary>{report.excluded.join(", ") || "None"}</details>
      {report.models && <p>Index target prediction · {report.models.walk_forward_n} walk-forward observations · Brier score, lower is better · Prior {report.models.brier.prior ?? "—"} · Logistic {report.models.brier.logistic ?? "—"} · Uncalibrated</p>}
      <a style={{display: "inline-block", marginTop: "1rem"}} className="action-button" download="backtest.csv" href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}>Export table CSV</a>
    </>}
  </PageCard></>;
}
