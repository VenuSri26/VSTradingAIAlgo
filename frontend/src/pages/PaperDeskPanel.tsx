import { useCallback, useEffect, useRef, useState } from "react";

type Row = {
  id:string; status:string; symbol:string; direction:string; strategy:string; reason:string; score:number;
  entry:number; stop:number; target:number; quantity:number; rr:number; expires:string;
  created:string; block?:string; opened?:string; closed?:string; exit_bid?:number;
  mark?:{stamp:string; valid_until:string; bid:number; sell:number; costs:number; net:number}|null;
  buy?:number; sell?:number; net?:number; costs?:number; R?:number; exit_reason?:string;
};
type Metrics = {n:number; net:number; expectancy:number|null; drawdown:number; avg_win:number|null; avg_loss:number|null};
type Lesson = {
  day:string; post:boolean; signals:number; exits:number; fees:number; net:number; data_alerts:number;
  summary:string; items:{id:string;symbol:string;strategy:string;condition:string;status:string;
    exit_reason?:string;block?:string;net?:number;lesson:string;prior_count:number;prior_stops:number;
    prior_wins:number;prior_mean_R:number|null;prior_ids:string;prior_examples:string;validation:string;tests:number;
    model_mae_R:number|null;baseline_mae_R:number|null}[];
};
type Review = {briefings?:{pre?:string;post?:string};locked:string[];latest?:Lesson;days:string[];minimum:number;checked:string;error?:string};

function DailyReview({desk}:{desk:Desk}){
  const auth=desk.connection;
  return <section aria-label="Daily learning">
    <h3>Session and daily learning</h3>
    <p>{auth?.connected?"Zerodha session connected":"Check Zerodha session"} · {auth?.fresh?"Fresh quotes":auth?.reason??"Awaiting data"} · {" "}
      <a href="/settings">Verify or renew sign-in</a></p>
    <p>Paper only · Updated every 30 seconds. Matches use earlier trading days with the same version, strategy, direction and market regime.</p>
    {(["active","shadow"] as const).map(book=>{
      const review=desk.learning?.[book], s=review?.latest;
      const label=book==="active"?"Active":"Weekly-v2 shadow";
      if(!review||review.error||!s) return <p key={book}>{label} · {review?.error?
        "Learning export unavailable. Check disk access and close open CSV files. Retrying automatically.":"Awaiting session records."}</p>;
      return <details key={book} open={book==="active"}>
        <summary>{label} · {s.day} · {s.post?"Post-market":"In progress"} · {s.signals} signals · {s.exits} exits · Net {amount(s.net)}</summary>
        <p>Fees {amount(s.fees)} · {s.data_alerts} data alerts · Checked {when(review.checked)}</p>
        {book==="active" && <details><summary>Market analysis · {s.day}</summary>
          <p>{review.briefings?.pre??"No pre-market summary recorded."}</p>
          <p>{review.briefings?.post??"Closing summary pending."}</p>
        </details>}
        {review.locked.length>0 && <p role="alert">Close locked CSV files for {review.locked.join(", ")}. Updates will retry.</p>}
        {!s.items.length && <p>{s.summary}</p>}
        {s.items.map(r=><article key={r.id} style={{marginBottom:12}}>
          <strong>{r.symbol} · {r.strategy} · {r.condition} · {r.exit_reason||r.status} · {amount(r.net)}</strong>
          <p>{r.block} {r.lesson}</p>
          <p>{r.prior_count} earlier matches · {r.prior_wins} wins · {r.prior_stops} stops · Mean R {r.prior_mean_R??"—"}</p>
          <p>{r.validation} · {r.tests} forward tests · Mean absolute error in R, matched {r.model_mae_R??"—"} / version {r.baseline_mae_R??"—"}</p>
          {r.prior_ids && <details><summary>Earlier trades and signal IDs</summary><p>{r.prior_examples}</p>{r.prior_ids}</details>}
        </article>)}
        <p>Requires {review.minimum} prior matches and {review.minimum} later outcomes. Research only. No automatic rule changes.</p>
        {review.days.includes(s.day) && <a download href={url+"/learning/"+book+"/"+s.day}>Download learning sheet · {s.day}</a>}
        <details><summary>Earlier learning sheets</summary>{review.days.filter(day=>day!==s.day).map(day=>
          <p key={day}><a download href={url+"/learning/"+book+"/"+day}>{day} · Learning</a>{" · "}
          <a download href={url+"/export/"+day+(book==="shadow"?"?shadow=true":"")}>Journal</a></p>)}</details>
      </details>;
    })}
  </section>;
}

type Desk = {
  connection?:{connected:boolean;fresh:boolean;reason?:string};
  learning?:Partial<Record<"active"|"shadow",Review>>;
  limits?:{planned_pct:number;count:number;min_rr:number;loss_pct:number};
  comparison?:Comparison;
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

type Pair = {id:string; active:Row|null; shadow:Row|null};
type Comparison = {
  checked:string|null; started:string|null; samples:number; ready:boolean; version:string;
  day:string; daily_active_net:number; file:boolean; pairs:Pair[];
};

function compareRows(rows:Row[],now:number){
  const open=rows.filter(r=>r.status==="OPEN");
  const exits=rows.filter(r=>r.status==="CLOSED");
  const valid=open.every(r=>r.mark && Date.parse(r.mark.valid_until)>now);
  return {
    signals:rows.filter(r=>r.status!=="VETO").length,
    vetoes:rows.filter(r=>r.status==="VETO").length,
    fills:rows.filter(r=>r.opened).length,
    open:open.length, closed:exits.length,
    realized:exits.reduce((sum,r)=>sum+(r.net??0),0),
    estimate:valid ? open.reduce((sum,r)=>sum+(r.mark?.net??0),0) : null
  };
}

function ComparePaper({desk}:{desk:Desk}){
  const [now,setNow]=useState(Date.now);
  useEffect(()=>{
    const timer=window.setInterval(()=>setNow(Date.now()),1000);
    return ()=>window.clearInterval(timer);
  },[]);
  const c=desk.comparison;
  if(!c) return <p role="status">Shadow comparison unavailable. Check the local desk.</p>;
  const healthy=c.ready && desk.stream.healthy && c.checked && now-Date.parse(c.checked)<15000;
  const status=desk.paused?"Entries paused":desk.phase!=="MARKET"?"Outside session":
    healthy?"Live comparison":"Waiting for fresh data";
  const accounts=(["active","shadow"] as const).map(key=>{
    const rows=c.pairs.flatMap(pair=>pair[key] ? [pair[key]!] : []);
    return {key,...compareRows(rows,now)};
  });
  const delta=accounts[1].realized-accounts[0].realized;
  return <section className="shadow-compare" aria-label="Weekly strategy comparison">
    <div className="shadow-heading">
      <h3>Weekly comparison · Paper only</h3>
      <span className={healthy && !desk.paused?"positive":""}>{status}</span>
    </div>
    <p>{c.started ? "Signals since "+when(c.started)+" IST" : "Waiting for the first shared observation"}
      {" · "}{amount(desk.capital)} each · {desk.risk_pct}% debit cap · Same Zerodha feed</p>
    <div className="table-scroll"><table className="data-table">
      <thead><tr>{["Strategy","Signals","Vetoes","Fills","Open","Exits","Realized net","Est. open P&L"].map(h=><th key={h}>{h}</th>)}</tr></thead>
      <tbody>{accounts.map(a=><tr key={a.key}>
        <td><strong>{a.key==="active"?desk.version+" · Active":c.version+" · Shadow"}</strong></td>
        <td>{a.signals}</td><td>{a.vetoes}</td><td>{a.fills}</td><td>{a.open}</td><td>{a.closed}</td>
        <td className={a.realized<0?"negative":a.realized>0?"positive":""}>{amount(a.realized)}</td>
        <td>{a.open ? amount(a.estimate) : "—"}</td>
      </tr>)}</tbody>
    </table></div>
    <p>Active full-day realized net {amount(c.daily_active_net)} · Earlier signals excluded from comparison.
      {accounts.some(a=>a.closed>0) && " Shadow minus active realized net "+amount(delta)+"."}</p>
    {!c.pairs.length && <p>No signals in the shared window yet.</p>}
    {c.pairs.map(pair=><div key={pair.id} className="shadow-pair">
      {(["active","shadow"] as const).map(key=>{
        const r=pair[key];
        return <div key={key}><strong>{key==="active"?"Active":"Shadow"} · {r?.status??"No signal"}</strong>
          {r && <><p>{r.symbol} · {r.strategy} · {r.score}/100 · {when(r.created)} IST</p>
            <p>{r.block ? r.block.replace(/_/g," ") : r.reason}</p>
            {(r.buy!=null || r.status==="PENDING") && <p>Qty {r.quantity} · {r.buy!=null?"Entry "+amount(r.buy):"Limit "+amount(r.entry)} · Stop {amount(r.stop)} · Target {amount(r.target)}</p>}
            {r.status==="OPEN" && <p>{r.mark && Date.parse(r.mark.valid_until)>now ?
              "Bid "+amount(r.mark.bid)+" · Est. net "+amount(r.mark.net) : "Waiting for a fresh bid"}</p>}
            {r.closed && <p>{r.exit_reason} · Exit {amount(r.sell)} · Net {amount(r.net)} · {when(r.closed)} IST</p>}
          </>}
        </div>;
      })}
    </div>)}
    {c.file && <a download href={url+"/export/"+c.day+"?shadow=true"}>Download shadow CSV · {c.day}</a>}
  </section>;
}

function PaperPositions({desk}:{desk:Desk}){
  const open=desk.active.filter(t=>t.status==="OPEN");
  const pending=desk.active.filter(t=>t.status==="PENDING");
  const last=desk.closed[0];
  return <section className="paper-positions" aria-label="Simulated paper trades">
    <h3>Paper trades · Simulated</h3>
    {import.meta.env.MODE==="desktop"&&<a href="/quant">Live opportunity monitor · spreads and missed setups</a>}
    <p>{!open.length && "No open positions. "}{desk.message}</p>
    {open.map(t=><PaperTrade key={t.id} trade={t}/>)}
    {pending.map(t=><article key={t.id}>
      <strong>Pending entry · {t.symbol} · {t.direction} · {t.strategy} · {t.score}/100</strong>
      <p>{t.reason}</p>
      <p>Limit {amount(t.entry)} · Stop {amount(t.stop)} · Target {amount(t.target)} ·
        Qty {t.quantity} · Net reward/risk {t.rr} · Expires {when(t.expires)} IST</p>
    </article>)}
    <ComparePaper desk={desk}/>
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
    <a href="/learning">Explore historical trades in Learning &amp; Intelligence →</a>
    {desk.limits&&<p>{desk.limits.planned_pct}% planned loss cap · {desk.limits.loss_pct}% daily cap · {desk.limits.count} entries per day · {desk.limits.min_rr}R minimum · <a href="/quant">Inspect screens</a></p>}
    <DailyReview desk={desk}/>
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
