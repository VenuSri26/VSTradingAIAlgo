import { useCallback, useEffect, useState } from "react";

type Row = {
  id:string; status:string; symbol:string; direction:string; strategy:string; reason:string; score:number;
  entry:number; stop:number; target:number; quantity:number; rr:number; expires:string;
  buy?:number; sell?:number; net?:number; costs?:number; R?:number; exit_reason?:string;
};
type Metrics = {n:number; net:number; expectancy:number|null; drawdown:number; avg_win:number|null; avg_loss:number|null};
type Desk = {
  webhook:boolean; queued:number; paused:boolean; version:string; score:number; capital:number; risk_pct:number; phase:string; message:string;
  stream:{connected?:boolean; healthy?:boolean; checked?:string; instruments?:number; error?:string; quotes?:Record<string,number|null>};
  active:Row[]; closed:Row[]; history:string[][]; files:string[]; groups:Record<string,Metrics>;
  alerts:{id:string;code:string;stamp:string;message:string}[];
  proposal?:{version:string;validated:boolean;score:number;minimum:number;train:Metrics;baseline:Metrics;candidate:Metrics;test_from:string};
};
const url="/_desktop/paper";
const when=(v:string)=>new Date(v).toLocaleString("en-IN",{timeZone:"Asia/Kolkata"});
const amount=(v:number|null|undefined)=> v==null ? "—" : v.toLocaleString("en-IN",{style:"currency",currency:"INR"});

export default function PaperDeskPanel(){
  const [desk,setDesk]=useState<Desk>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const load=useCallback(async()=>{
    try {
      const r=await fetch(url,{cache:"no-store"});
      if(!r.ok) throw Error();
      setDesk(await r.json());
    } catch { setDesk(undefined); }
  },[]);
  useEffect(()=>{ void load(); const timer=window.setInterval(load,4000); return ()=>clearInterval(timer); },[load]);
  async function act(action:string,version?:string){
    if(version && !window.confirm(action+" "+version+" for future paper signals?")) return;
    setBusy(true);
    setError("");
    try {
      const r=await fetch(url+"/control",{method:"POST",headers:{"Content-Type":"application/json","X-Paper-Mode":"simulation"},
        body:JSON.stringify({action,version})});
      if(!r.ok) throw Error();
      await load();
    } catch {setError("Control unsuccessful. Check the current policy and open trades.");}
    finally {setBusy(false);}
  }
  if(!desk) return <p>Waiting for local paper status…</p>;
  const {stream,proposal:p}=desk;
  const recent=stream.checked && Date.now()-Date.parse(stream.checked)<15000;
  return <section className="panel" style={{padding:18,minWidth:0}}>
    <span className="eyebrow">Simulated execution · Broker orders disabled</span>
    <h2>Auto Paper · {desk.paused?"Paused":desk.phase==="OFF"?"Outside schedule":stream.healthy && recent?"Monitoring":"Waiting for fresh data"}</h2>
    <p>{amount(desk.capital)} capital · {desk.risk_pct}% maximum debit · {desk.version} · Score floor {desk.score}</p>
    <button disabled={busy} onClick={()=>act(desk.paused?"resume":"pause")}>{desk.paused?"Resume paper entries":"Pause paper entries"}</button>
    {" "}<a href="/settings">Kite sign-in</a>
    {error && <p role="alert">{error}</p>}
    <p>{desk.phase} · Kite stream {stream.connected?"connected":"offline"} · {stream.instruments ?? 0} instruments ·
      {stream.checked && " Checked "+when(stream.checked)} {stream.error}</p>
    {Object.entries(stream.quotes??{}).map(([k,v])=><span key={k}>{k} {v??"—"}　</span>)}
    <h3>Ranked signals and open positions</h3>
    {!desk.active.length && <p>{desk.message}</p>}
    {desk.active.map(t=><article key={t.id}>
      <strong>{t.status} · {t.symbol} · {t.direction} · {t.strategy} · {t.score}/100</strong>
      <p>{t.reason}</p>
      <p>Entry limit {amount(t.entry)} · Simulated fill {amount(t.buy)} · Stop {amount(t.stop)} · Target {amount(t.target)} ·
        Qty {t.quantity} · Net reward/risk {t.rr} · Signal expires {when(t.expires)}</p>
    </article>)}
    <h3>Local alerts</h3>
    <p>{desk.webhook ? "Webhook enabled · "+desk.queued+" awaiting delivery" : "Local only · Webhook not configured"}</p>
    <div style={{maxHeight:190,overflow:"auto",overflowWrap:"anywhere"}} aria-live="polite">
      {desk.alerts.slice(0,15).map(a=><p key={a.id}><strong>{a.code} · {when(a.stamp)}</strong><br/>{a.message}</p>)}
      {!desk.alerts.length && "No alerts yet."}
    </div>
    <h3>Simulated journal</h3>
    {desk.files.length>0 && <a download href={url+"/export/"+desk.files[0].slice(0,10)}>Download latest CSV · {desk.files[0]}</a>}
    <details><summary>All daily exports and recent exits</summary>
      {desk.files.map(f=><p key={f}><a download href={url+"/export/"+f.slice(0,10)}>{f}</a></p>)}
      {desk.closed.map(t=><p key={t.id}>{t.symbol} · {t.strategy} · {t.exit_reason} · {amount(t.buy)} → {amount(t.sell)} ·
        Fees {amount(t.costs)} · Net {amount(t.net)} · {t.R}R</p>)}
    </details>
    <details><summary>Journal learning and policy review</summary>
      <div className="table-scroll"><table className="data-table"><thead><tr>
        {["Group","Trades","Net","Expectancy","Drawdown","Avg win","Avg loss"].map(h=><th key={h}>{h}</th>)}
      </tr></thead><tbody>{Object.entries(desk.groups).map(([k,v])=><tr key={k}>
        <td>{k}</td><td>{v.n}</td><td>{amount(v.net)}</td><td>{amount(v.expectancy)}</td>
        <td>{amount(v.drawdown)}</td><td>{amount(v.avg_win)}</td><td>{amount(v.avg_loss)}</td>
      </tr>)}</tbody></table></div>
      {p ? <>
        <p>{p.version} · Raise floor to {p.score} · {p.validated?"Validated for review":"Insufficient evidence or no improvement"}</p>
        <p>Training trades {p.train.n} · Holdout from {p.test_from==="9999"?"pending":p.test_from} · Minimum {p.minimum} ·
          Baseline {amount(p.baseline.net)} ({p.baseline.n}) · Candidate {amount(p.candidate.net)} ({p.candidate.n})</p>
        <button disabled={busy||!p.validated||desk.active.length>0} onClick={()=>act("approve",p.version)}>Approve validated policy</button>
      </> : <p>Waiting for journal evidence.</p>}
      {desk.history.length>0 && <button disabled={busy||desk.active.length>0} onClick={()=>act("rollback",desk.version)}>Roll back policy</button>}
    </details>
  </section>;
}
