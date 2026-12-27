import { useEffect, useState } from "react";

type Stats = { days: number; trades: number; wins: number; stops: number; net: number; breaches: number };
type Study = { capital: number; name: string; paired: Stats; missing: number; regimes: Record<string, Stats> };
type Live = { phase: string; checked?: string; spot?: number; vix?: number; reason?: string;
  fresh?: boolean; regime?: { trend: string; volatility: string };
  signals?: Record<string,Record<string,{status: string; strike?: number; side?: string; bid?: number; ask?: number}>> };
const names: Record<string,string> = {
  breakout: "Opening range", confirmed: "Two closes", trend: "Trend confirmation",
  reentry: "Bollinger + RSI", selector: "First qualifying setup",
  screened: "First setup + filters", reentry_screened: "Bollinger + RSI + filters",
};
const money = (n:number) => n.toLocaleString("en-IN",{style:"currency",currency:"INR"});

export default function AnalysisDesk() {
  const [data,setData] = useState<{ latest: Live; summary: Study[] }>();
  const [capital,setCapital] = useState(100000);
  const [failed,setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const res = await fetch("/_desktop/analysis",{cache:"no-store"});
        if (!res.ok) throw Error();
        const next = await res.json();
        if (active) { setData(next); setFailed(false); }
      } catch { if (active) setFailed(true); }
    }
    void refresh();
    const timer = window.setInterval(refresh,15000);
    return () => { active = false; window.clearInterval(timer); };
  },[]);
  const live = failed ? undefined : data?.latest;
  const rows = data?.summary.filter(row=>row.capital===capital) ?? [];
  return <section className="panel" style={{padding:18,minWidth:0}}>
    <span className="eyebrow">Zerodha · Read only · Orders off</span>
    <h2>NIFTY analysis · {live?.phase.split("_").join(" ") ?? (failed ? "Unavailable" : "Loading")}</h2>
    <p>08:30–16:00 IST on exchange trading days · Completed 3-minute bars during regular trading</p>
    {live && live.phase !== "OFF" && <>
      <p>{live.checked && new Date(live.checked).toLocaleTimeString("en-IN",{timeZone:"Asia/Kolkata"})}
        {" IST · "}{live.fresh ? "Fresh at check" : "No fresh quotes"} · {live.reason?.split("_").join(" ")}
        {live.spot && " · NIFTY " + live.spot + " · VIX " + live.vix}
        {live.regime && " · " + live.regime.trend + " · " + live.regime.volatility + " volatility"}</p>
      {Object.entries(live.signals ?? {}).map(([name,accounts])=>{
        const q = accounts[String(capital)];
        return <p key={name}>{names[name]} · {money(capital)} · {q.status.split("_").join(" ")}
          {q.strike && " · " + q.strike + " " + q.side + " · Bid " + q.bid + " / Ask " + q.ask}</p>;
      })}
    </>}
    <h3>Weekly strategy comparison · January 2025 – May 2026</h3>
    <select aria-label="Strategy comparison capital" value={capital} onChange={e=>setCapital(Number(e.target.value))}>
      <option value="10000">₹10,000</option><option value="100000">₹1,00,000</option>
    </select>
    {rows.length > 0 && <>
      <p>{rows[0].paired.days} comparable dates · {rows[0].missing} incomplete · One lot · 5% debit cap · Daily capital reset · Queued exits</p>
      <div className="table-scroll"><table className="data-table">
        <thead><tr>{["Rule","Trades","Wins","Stop triggers","Net after costs","5% breaches"].map(h=><th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.map(({name,paired:s,regimes})=><tr key={name}>
          <td><details><summary>{names[name]}</summary>{Object.entries(regimes).map(([k,v])=>
            <p key={k}>{k.split("_").join(" ")} · {v.trades} trades · {money(v.net)}</p>)}</details></td>
          <td>{s.trades}</td><td>{s.wins}</td><td>{s.stops}</td><td>{s.trades ? money(s.net) : "No fills"}</td><td>{s.breaches}</td>
        </tr>)}</tbody>
      </table></div>
      <p>Expand a rule for regime results. Filters require estimated costs ≤3% of premium and at least 20 lots in each of three prior bars.
        Historical volume is a liquidity estimate. Live observations use the current bid and ask.</p>
      <a href="/_desktop/selection.json" download>Download research and session results</a>
    </>}
  </section>;
}
