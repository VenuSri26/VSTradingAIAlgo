import { useCallback, useEffect, useRef, useState } from "react";

type Row = {
  id:string; status:string; symbol:string; direction:string; strategy:string; reason:string; score:number;
  entry:number; stop:number; target:number; quantity:number; rr:number; expires:string;
  opened?:string; closed?:string; exit_bid?:number;
  mark?:{stamp:string; valid_until:string; bid:number; sell:number; costs:number; net:number}|null;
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

function usePaperStatus(){
  const [desk,setDesk]=useState<Desk>();
  const seq=useRef(0);
  const load=useCallback(async()=>{
    const request=++seq.current;
    try {
      const r=await fetch(url,{cache:"no-store",signal:AbortSignal.timeout(6000)});
      if(!r.ok) throw Error();
      const data:Desk=await r.json();
      if(request===seq.current) setDesk(data);
    } catch { if(request===seq.current) setDesk(undefined); }
  },[]);
  useEffect(()=>{
    let disposed=false;
    let timer:number;
    async function poll(){
      await load();
      if(!disposed) timer=window.setTimeout(poll,2000);
    }
    void poll();
    return ()=>{disposed=true; ++seq.current; window.clearTimeout(timer);};
  },[load]);
  return {desk,load};
}

function PaperTrade({trade:t}:{trade:Row}){
  const [now,setNow]=useState(Date.now);
  const open=t.status==="OPEN";
  useEffect(()=>{
    if(!open) return;
    const timer=window.setInterval(()=>setNow(Date.now()),1000);
    return ()=>window.clearInterval(timer);
  },[open]);
  const mark=open && t.mark && Date.parse(t.mark.valid_until)>now ? t.mark : null;
  const net=open ? mark?.net : t.net;
  const reason=t.exit_reason==="STOP"?"Stop-loss":t.exit_reason==="TARGET"?"Target":t.exit_reason==="SESSION_END"?"Session end":t.exit_reason;
  return <article className="paper-trade">
    <div className="paper-trade-title">
      <div>
        <span className="paper-state">{open?"OPEN":"CLOSED · "+reason}</span>
        <strong>{t.symbol}</strong>
        <div>{t.strategy} · {t.direction} · Qty {t.quantity} · {t.score}/100</div>
      </div>
      <div>
        {open?"Est. net P&L if closed now":"Realized net P&L"}
        <strong className={net==null||net===0?"":net>0?"positive":"negative"}>{amount(net)}</strong>
      </div>
    </div>
    <dl>
      <div><dt>Entry fill</dt><dd>{amount(t.buy)}</dd></div>
      <div><dt>Stop-loss</dt><dd>{amount(t.stop)}</dd></div>
      <div><dt>Target</dt><dd>{amount(t.target)}</dd></div>
      <div><dt>{open?"Live bid":"Exit bid"}</dt><dd>{amount(open?mark?.bid:t.exit_bid)}</dd></div>
      <div><dt>{open?"Est. exit":"Exit fill"}</dt><dd>{amount(open?mark?.sell:t.sell)}</dd></div>
      <div><dt>{open?"Est. fees":"Fees"}</dt><dd>{amount(open?mark?.costs:t.costs)}</dd></div>
    </dl>
    <div>{t.opened && "Entered "+when(t.opened)+" IST · "}
      {open ? mark ? "Monitoring exit · Bid as of "+when(mark.stamp)+" IST · Includes simulated slippage and fees"
        : "Exit pending · Waiting for a fresh bid covering the full quantity"
        : t.closed && "Exited "+when(t.closed)+" IST"}
    </div>
  </article>;
}

function PaperPositions({desk}:{desk:Desk}){
  const open=desk.active.filter(t=>t.status==="OPEN");
  const pending=desk.active.filter(t=>t.status==="PENDING");
  const last=desk.closed[0];
  return <section className="paper-positions" aria-label="Simulated paper trades">
    <h3>Paper trades · Simulated</h3>
    <p>{!open.length && "No open positions. "}{desk.message}</p>
    {open.map(t=><PaperTrade key={t.id} trade={t}/>)}
    {pending.map(t=><article key={t.id}>
      <strong>Pending entry · {t.symbol} · {t.direction} · {t.strategy} · {t.score}/100</strong>
      <p>{t.reason}</p>
      <p>Limit {amount(t.entry)} · Stop {amount(t.stop)} · Target {amount(t.target)} ·
        Qty {t.quantity} · Net reward/risk {t.rr} · Expires {when(t.expires)} IST</p>
    </article>)}
    {last && <><h4>Latest exit</h4><PaperTrade trade={last}/></>}
  </section>;
}

export function PaperOverview(){
  const {desk}=usePaperStatus();
  return desk ? <PaperPositions desk={desk}/> : <p>Waiting for local paper status…</p>;
}

export default function PaperDeskPanel(){
  const {desk,load}=usePaperStatus();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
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
    <PaperPositions desk={desk}/>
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
