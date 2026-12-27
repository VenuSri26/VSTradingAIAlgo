import { useEffect, useState } from "react";

type Trade = {
  strike: number; option_type: string; opened_at: string; closed_at: string;
  entry_price: number; close_price: number; monitor_events: number;
  estimated_costs: number; net_pnl: number;
};
type Day = { date: string; expiry: string; trade: Trade | null; outcome: string };
type Replay = {
  running: boolean; capital?: string; error?: string;
  result?: { run: string; completed: string; accounts: Record<string, Day[]> };
};
const api = "/_desktop/history";
const money = (value: number) => value.toLocaleString("en-IN", {
  style: "currency", currency: "INR", maximumFractionDigits: 2,
});
const time = (value: string) => new Date(value).toLocaleTimeString("en-GB", {
  timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit",
});

export default function HistoricalPaper() {
  const [state, setState] = useState<Replay>();
  const [capital, setCapital] = useState("100000");
  const [error, setError] = useState("");
  const [starting, setStarting] = useState(false);
  useEffect(() => {
    let active = true;
    let timer: number;
    async function refresh() {
      try {
        const response = await fetch(api, { cache: "no-store" });
        if (!response.ok) throw Error();
        const data: Replay = await response.json();
        if (active) { setState(data); setError(""); }
      } catch {
        if (active) setError("Cannot read local replay status.");
      }
      if (active) timer = window.setTimeout(refresh, 2500);
    }
    void refresh();
    return () => { active = false; window.clearTimeout(timer); };
  }, []);

  async function start() {
    setStarting(true);
    try {
      const response = await fetch(api + "/run", {
        method: "POST", headers: { "X-Paper-Mode": "historical" },
      });
      if (!response.ok && response.status !== 409) throw Error();
      setState(previous => ({ ...previous, running: true, error: "" }));
    } catch { setError("Could not start historical replay."); }
    finally { setStarting(false); }
  }

  const result = state?.result;
  const days = result?.accounts[capital] ?? [];
  const trades = days.flatMap(day => day.trade ? [day.trade] : []);
  const breaches = trades.filter(t => t.net_pnl < -Number(capital) * 0.02).length;
  const download = api + "/" + result?.run + "/" + capital + "/";
  return <section className="panel" style={{ padding: 18, minWidth: 0 }}>
    <span className="eyebrow">Historical paper trading · Live orders off</span>
    <h2>Weekly NIFTY opening range</h2>
    <p>April–May 2026 · One lot per session · 5% premium and fees cap · 2% planned loss limit</p>
    <p>Entries use the next open. Monitoring uses liquid 3-minute closes with ₹0.50 slippage per side.
      Intrabar moves and live bid/ask checks are excluded.</p>
    <div style={{ display: "flex", gap: 14, flexWrap: "wrap", alignItems: "center" }}>
      <button disabled={!state || starting || state.running} onClick={start}>
        {state?.running ? "Replaying " + (state.capital ? money(Number(state.capital)) : "…")
          : "Run both paper accounts"}
      </button>
      <select aria-label="Historical capital" value={capital} onChange={e => setCapital(e.target.value)}>
        <option value="10000">₹10,000</option><option value="100000">₹1,00,000</option>
      </select>
      {result && <>
        <a href={download + "journal"} download>Journal CSV</a>
        <a href={download + "reports"} download>Daily reports JSONL</a>
      </>}
    </div>
    {(error || state?.error) && <p role="alert">{error || state?.error}</p>}
    {result && <>
      <p>Last completed run · {new Date(result.completed).toLocaleString("en-IN")} · {days.length} sessions ·
        {" "}{trades.length} closed · {days.length - trades.length} skipped · {trades.filter(t => t.net_pnl > 0).length} wins ·
        {" "}{trades.reduce((n,t) => n + t.monitor_events, 0)} monitor events</p>
      <strong>Net after costs {money(trades.reduce((n,t) => n + t.net_pnl, 0))}</strong>
      {breaches > 0 && <p style={{ color: "#ffc46b" }}>{breaches} of {trades.length} trades lost more than the 2% planned limit. Stops use the next eligible closing mark.</p>}
      <p>Journal reconciled · Pre-market and closing reports generated for each session · No open positions</p>
      <details><summary>Review entries, exits and skipped days</summary>
        <div className="table-scroll" style={{ maxHeight: 360, overflow: "auto" }}>
          <table className="data-table"><thead><tr>
            {["Date","Expiry","Contract","Entry IST","Exit IST","Checks","Outcome","Fees","Net"].map(x => <th key={x}>{x}</th>)}
          </tr></thead><tbody>{days.map(({ date, expiry, trade: t, outcome }) =>
            <tr key={date}><td>{date}</td><td>{expiry}</td>
              <td>{t && t.strike + " " + t.option_type}</td>
              <td>{t && time(t.opened_at) + " · " + money(t.entry_price)}</td>
              <td>{t && time(t.closed_at) + " · " + money(t.close_price)}</td>
              <td>{t?.monitor_events}</td><td>{outcome.split("_").join(" ")}</td>
              <td>{t && money(t.estimated_costs)}</td><td>{t && money(t.net_pnl)}</td>
            </tr>)}</tbody></table>
        </div>
      </details>
    </>}
  </section>;
}
