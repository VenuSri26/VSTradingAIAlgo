import { useEffect, useState } from "react";
import { PageCard, StatTile } from "../components/PageCard";
import { ResearchComparison } from "../components/ResearchComparison";
import { api } from "../services/api";
import type { IndexStrategyPreset, StrategyLabResult } from "../types/operations";

const strategyPresets: Record<IndexStrategyPreset, { name: string; rule: string }> = {
  nifty_opening_range: {
    name: "Opening range baseline",
    rule: "Enter after the first close outside the 15-minute opening range.",
  },
  nifty_opening_range_directional: {
    name: "Opening range with direction filter",
    rule: "Take the first breakout only if it agrees with the direction of the first 15 minutes. A flat open-to-close move skips the session.",
  },
  nifty_opening_range_two_close: {
    name: "Opening range with two-close confirmation",
    rule: "Wait for two consecutive closes outside the same boundary of the 15-minute opening range.",
  },
  nifty_opening_range_retest: {
    name: "Opening range with retest",
    rule: "After a breakout, wait for a later candle to touch the same boundary and close outside it. An inside close resets the setup.",
  },
};

export function StrategyLabPage() {
  const [payload, setPayload] = useState("");
  const [strategy, setStrategy] = useState<IndexStrategyPreset | "from_json">("from_json");
  const [result, setResult] = useState<StrategyLabResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  useEffect(() => {
    api.getStrategySample()
      .then((sample) => setPayload((current) => current || JSON.stringify(sample, null, 2)))
      .catch((e) => setError(String(e)));
  }, []);
  async function loadFile(file: File) {
    try {
      const contents = await file.text();
      setPayload(JSON.stringify(JSON.parse(contents), null, 2));
      setError(null);
      setResult(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }
  async function run() {
    setRunning(true); setError(null); setResult(null);
    try {
      const input = JSON.parse(payload) as Record<string, unknown>;
      const request = strategy === "from_json"
        ? input
        : { name: strategyPresets[strategy].name, strategy, candles: input.candles };
      setResult(await api.validateStrategy(request));
    }
    catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { setRunning(false); }
  }
  const summary = result?.summary as Record<string, number | null> | undefined;
  const folds = result?.walk_forward_results ?? [];
  const openingRangeSessions = result?.opening_range_sessions ?? [];
  const inPoints = result?.result_unit === "index_points";
  const amount = (value: number | null | undefined) => value == null ? "—" : inPoints ? `${value} pts` : `₹${value}`;
  const formatTime = new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Kolkata",
  });
  return <div className="page-stack">
    {error ? <div className="error-box">{error}</div> : null}
    <ResearchComparison />
    <PageCard title="Strategy Validation Input" accent="#38bdf8">
      <div className="strategy-input-controls">
        <label>Strategy
          <select value={strategy} disabled={running} onChange={(e) => setStrategy(e.target.value as typeof strategy)}>
            <option value="from_json">Use settings from JSON</option>
            {(Object.keys(strategyPresets) as IndexStrategyPreset[]).map((preset) =>
              <option key={preset} value={preset}>{strategyPresets[preset].name}</option>)}
          </select>
        </label>
        <label>Load candle JSON
          <input type="file" accept=".json,application/json" disabled={running} onChange={(e) => {
            const file = e.currentTarget.files?.[0];
            if (file) void loadFile(file);
            e.currentTarget.value = "";
          }} />
        </label>
      </div>
      {strategy !== "from_json" ? <p className="muted-text">{strategyPresets[strategy].rule} Presets read the candles and use fixed settings. Load full NSE sessions of three-minute Nifty index candles.</p> : null}
      <textarea aria-label="Strategy JSON" className="strategy-editor" value={payload} onChange={(e) => setPayload(e.target.value)} spellCheck={false} />
      <button className="action-button safe-action" type="button" onClick={run} disabled={running}>{running ? "Running…" : "Run Conservative Validation"}</button>
      <p className="muted-text">Signals execute on the next candle. Same-candle stop/target ambiguity is treated as stop-loss. No production strategy is promoted automatically.</p>
    </PageCard>
    {result ? <>
      {result.opening_range ? <PageCard title="Opening Range">
        <p>{result.opening_range.session_date} · {result.opening_range.range_minutes} minutes · {result.opening_range.range_low}–{result.opening_range.range_high}</p>
      </PageCard> : null}
      {openingRangeSessions.length > 1 ? <PageCard title="Opening-Range Sessions">
        <div className="table-scroll"><table className="data-table">
          <thead><tr><th>Session</th><th>Range</th><th>Signal</th><th>Outcome</th><th>Net points</th></tr></thead>
          <tbody>{openingRangeSessions.map((session) => <tr key={session.session_date}>
            <td>{session.session_date}</td>
            <td>{session.range_low}–{session.range_high}</td>
            <td>{session.signal?.side ?? "—"}</td>
            <td>{session.outcome.toLowerCase().replace(/_/g, " ")}</td>
            <td>{amount(session.net_points)}</td>
          </tr>)}</tbody>
        </table></div>
      </PageCard> : null}
      <PageCard title="Validation Summary">
          <div className="stat-grid"><StatTile label="Status" value={result?.promotion_status ?? "RESEARCH ONLY"} /><StatTile label="Trades" value={summary?.total ?? "—"} /><StatTile label="Win rate" value={summary?.win_rate == null ? "—" : `${summary.win_rate}%`} /><StatTile label={inPoints ? "Net index points" : "Net P&L"} value={amount(summary?.net_pnl)} /></div>
        <p>{result.strategy ? strategyPresets[result.strategy].name : result.name}</p>
        <div className="stat-grid">
          <StatTile label="Average per trade" value={amount(summary?.expectancy)} />
          <StatTile label="Max drawdown" value={amount(summary?.max_drawdown)} />
        </div>
        <pre className="json-view">{JSON.stringify(result.summary, null, 2)}</pre>
      </PageCard>
      {folds.length ? <PageCard title="Walk-Forward Test Windows">
        <div className="table-scroll"><table className="data-table">
          <thead><tr><th>Start (IST)</th><th>End (IST)</th><th>Signals</th><th>Trades</th><th>Net P&amp;L</th><th>Max drawdown</th></tr></thead>
          <tbody>{folds.map((fold) => <tr key={fold.test_start_at}>
            <td>{formatTime.format(new Date(fold.test_start_at))}</td>
            <td>{formatTime.format(new Date(fold.test_end_at))}</td>
            <td>{fold.signal_count}</td><td>{fold.summary.total}</td>
            <td>{amount(fold.summary.net_pnl)}</td>
            <td>{amount(fold.summary.max_drawdown)}</td>
          </tr>)}</tbody>
        </table></div>
      </PageCard> : null}
      {result.purged_walk_forward_splits?.length ? <PageCard title="Purged Walk-Forward Splits">
        <pre className="json-view">{JSON.stringify(result.purged_walk_forward_splits, null, 2)}</pre>
      </PageCard> : null}
      {result.research_trial_certification?.status !== undefined && result.research_trial_certification.status !== "NOT_REQUESTED"
        ? <PageCard title="Research Trial Certification">
          <pre className="json-view">{JSON.stringify(result.research_trial_certification, null, 2)}</pre>
        </PageCard> : null}
      <PageCard title="Replay Trades"><pre className="json-view">{JSON.stringify(result.trades, null, 2)}</pre></PageCard>
    </> : null}
  </div>;
}
