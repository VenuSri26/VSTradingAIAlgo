import { useState } from "react";
import { PageCard } from "./PageCard";

const columns = ["sessions", "trades", "wins", "losses", "net", "drawdown", "expectancy", "profit_factor", "double_cost_net"] as const;
type Observation = {session_date: string; status: string; side?: string; regime?: {trend: string}; net_inr?: number};
type Row = { observations?: Observation[]; strategy: string; unresolved: string[]; common: Partial<Record<typeof columns[number], number | null>> };
type Report = {
  purpose: string; sessions: number; excluded: string[]; leaderboard: Row[];
  quality?: {option_bars: number; missing_option_bars: number; zero_volume_bars: number; contracts: number}[];
  models?: {walk_forward_n: number; brier: {prior: number | null; logistic: number | null}};
};
const format = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

export function parseReport(text: string): Report {
  const data = JSON.parse(text);
  if (data?.purpose !== "RESEARCH_ONLY" || data.decision !== "NO_TRADE" ||
      data.qualification !== "NO QUALIFIED STRATEGY" || !Number.isInteger(data.sessions) || data.sessions < 0
      || !Array.isArray(data.excluded) || data.excluded.length > data.sessions || !data.excluded.every((d: unknown) => typeof d === "string")
      || !Array.isArray(data.leaderboard) || !data.leaderboard.length
      || new Set(data.leaderboard.map((r: Row) => r.strategy)).size !== data.leaderboard.length
      || !data.leaderboard.every((row: Row) => /^nifty_opening_range[a-z_]*$/.test(row?.strategy)
        && typeof row.strategy === "string" && Array.isArray(row.unresolved)
        && row.common?.sessions === data.sessions - data.excluded.length
        && columns.every(k => row.common[k] == null || Number.isFinite(row.common[k])))) {
    throw new Error("Choose a Strategy Lab competition JSON report.");
  }
  for (const row of data.leaderboard) {
    if (row.observations !== undefined && (!Array.isArray(row.observations) ||
        !row.observations.every((r: Observation) => typeof r.session_date === "string" &&
          /^\d{4}-\d{2}-\d{2}$/.test(r.session_date) && typeof r.status === "string" &&
          (r.side == null || typeof r.side === "string") &&
          (r.regime == null || typeof r.regime.trend === "string") &&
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
  const sessions = rows.flatMap(row => (row.observations ?? [])
    .filter(r => (!start || r.session_date >= start) && (!end || r.session_date <= end))
    .map(r => ({...r, strategy: row.strategy, excluded: report!.excluded.includes(r.session_date)})));
  const csv = [["strategy", ...columns, "unresolved"], ...rows.map(row =>
    [row.strategy, ...columns.map(k => row.common[k]), row.unresolved.length])]
    .map(parts => parts.join(",")).join("\n");
  return <PageCard title="Options backtest comparison" accent="#38bdf8">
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
      <p>Research only · {report.sessions - report.excluded.length} of {report.sessions} comparable sessions · No qualified strategy</p>
      <div className="table-scroll"><table className="data-table">
        <thead><tr><th>Preset</th><th>Trades</th><th>Wins</th><th>Losses</th><th>Net ₹</th><th>Drawdown ₹</th>
          <th>Average ₹</th><th>Profit factor</th><th>Double costs ₹</th><th>Unresolved dates overall</th></tr></thead>
        <tbody>{rows.map(row => <tr key={row.strategy}>
          <td>{row.strategy.replace("nifty_opening_range", "").replace(/_/g, " ").trim() || "Baseline"}</td>
          {columns.slice(1).map(k => <td key={k}>{row.common[k] == null ? "—" : format.format(row.common[k]!)}</td>)}
          <td>{row.unresolved.length}</td>
        </tr>)}</tbody>
      </table></div>
      {report.quality && <p>Archive coverage · {report.quality.reduce((s,q) => s+q.contracts,0)} contract sessions · {report.quality.reduce((s,q) => s+q.option_bars,0)} bars · {report.quality.reduce((s,q) => s+q.missing_option_bars,0)} missing within saved contracts · {report.quality.reduce((s,q) => s+q.zero_volume_bars,0)} zero volume</p>}
      {rows.some(r => r.observations) && <details><summary>Inspect backtest sessions</summary>
        <p>Date filters apply to the session list and JSON export only. Regimes are rule estimates.</p>
        <div className="strategy-input-controls">
          <label>From<input type="date" value={start} onChange={e => setStart(e.target.value)}/></label>
          <label>Through<input type="date" value={end} onChange={e => setEnd(e.target.value)}/></label>
        </div>
        {start && end && start > end ? <p role="alert">End date precedes start date.</p> : <>
          <div className="table-scroll"><table className="data-table">
            <thead><tr><th>Date</th><th>Preset</th><th>Status</th><th>Included</th><th>Side</th><th>Trend</th><th>Net ₹</th></tr></thead>
            <tbody>{sessions.map(r => <tr key={r.strategy + r.session_date}>
              <td>{r.session_date}</td><td>{r.strategy.replace(/_/g, " ")}</td><td>{r.status}</td>
              <td>{r.excluded ? "No" : "Yes"}</td><td>{r.side ?? "—"}</td><td>{r.regime?.trend ?? "—"}</td>
              <td>{r.net_inr == null ? "—" : format.format(r.net_inr)}</td>
            </tr>)}</tbody>
          </table></div>
          <a download="backtest-sessions.json" href={"data:application/json;charset=utf-8," +
            encodeURIComponent(JSON.stringify({purpose: "RESEARCH_ONLY", sessions}))}>Export filtered sessions JSON</a>
        </>}
      </details>}
      <details><summary>Excluded dates</summary>{report.excluded.join(", ") || "None"}</details>
      {report.models && <p>Index target prediction · {report.models.walk_forward_n} walk-forward observations · Brier score, lower is better · Prior {report.models.brier.prior ?? "—"} · Logistic {report.models.brier.logistic ?? "—"} · Uncalibrated</p>}
      <a className="action-button" download="backtest.csv" href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}>Export table CSV</a>
    </>}
  </PageCard>;
}
