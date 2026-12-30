import { useEffect, useState } from "react";
import "./Intelligence.css";

type Trade = {
  id:string; version:string; status:string; strategy:string; condition:string; direction:string;
  symbol:string; quantity:number; contract_expiry:string; score:number; reason:string; signal_at:string;
  opened?:string; closed?:string; expires:string; block?:string; exit_reason?:string;
  entry:number; stop:number; target:number; risk:number; initial_risk?:number; rr:number;
  buy?:number; sell?:number; costs?:number; R?:number; net?:number; entry_bid?:number; entry_ask?:number; exit_bid?:number;
  lesson:string; prior_count:number; prior_wins:number; prior_stops:number; prior_mean_R:number|null;
  prior_ids:string; tests:number; model_mae_R:number|null; baseline_mae_R:number|null; validation:string;
};
type Day = {day:string; items:Trade[]; briefings:{pre?:string;post?:string}; data_alerts:number; post:boolean};
type Book = {checked:string; minimum:number; sessions:Day[]};
type Stats = {n:number; net:number; drawdown:number; expectancy:number|null};
type HistoryData = {version:string; risk_pct:number; books:{active?:Book;shadow?:Book};
  proposal?:{version:string;parent:string;score:number;train:Stats;baseline:Stats;candidate:Stats;
    validated:boolean;minimum:number;through:string;test_from:string;reason:string}};
const cash=(x?:number|null)=>x==null?"—":x.toLocaleString("en-IN",{style:"currency",currency:"INR"});
const stamp=(x?:string)=>x?new Date(x).toLocaleString("en-IN",{timeZone:"Asia/Kolkata",hour12:false}):"—";
const tone=(n:number)=>n>0?"gain":n<0?"loss":"";
const rate=(n:number,d:number)=>d?(100*n/d).toFixed(1)+"%":"—";
const units=(x?:number|null)=>x==null?"—":x.toFixed(3)+"R";
const total=(trades:Trade[])=>trades.reduce((n,t)=>n+(t.net??0),0);

export function reconcile(t:Trade){
  if(t.status!=="CLOSED"||t.buy==null||t.sell==null||t.net==null||t.costs==null)return null;
  const gross=Math.round((t.sell-t.buy)*t.quantity*100)/100;
  const matches=Math.round((gross-t.costs)*100)===Math.round(t.net*100);
  return {gross,matches,overrun:t.initial_risk==null?null:Math.max(0,-t.net-t.initial_risk)};
}

export function performance(rows:Trade[]){
  const done=rows.filter(t=>t.status==="CLOSED" && t.net!=null).sort((a,b)=>a.closed!.localeCompare(b.closed!));
  let level=0, peak=0, drawdown=0;
  for(const t of done){level+=t.net!;peak=Math.max(peak,level);drawdown=Math.max(drawdown,peak-level);}
  const wins=done.filter(t=>t.net!>0), losses=done.filter(t=>t.net!<0);
  const avg=(a:Trade[])=>a.length?total(a)/a.length:null;
  return {n:done.length, net:level, drawdown, wins:wins.length, losses:losses.length,
    avgWin:avg(wins),avgLoss:avg(losses),expectancy:avg(done),fees:done.reduce((a,t)=>a+(t.costs??0),0)};
}

function Evidence({t,book,jump}:{t:Trade;book:Book;jump:(day:string,id:string)=>void}){
  const audit=reconcile(t);
  const ids=new Set(t.prior_ids.split(" | ").filter(Boolean));
  const examples=book.sessions.flatMap(s=>s.items.filter(x=>ids.has(x.id)&&x.status==="CLOSED").map(x=>({day:s.day,x})));
  const fields=[
    ["Signal · IST",stamp(t.signal_at)],["Expiry",t.contract_expiry],["Quantity",t.quantity],["Score",t.score],
    ["Planned entry",cash(t.entry)],["Stop",cash(t.stop)],["Target",cash(t.target)],["Reward / risk",t.rr],
    ["Entry · IST",stamp(t.opened)],["Simulated buy",cash(t.buy)],["Entry bid / ask",cash(t.entry_bid)+" / "+cash(t.entry_ask)],["Initial risk",cash(t.initial_risk)],
    ["Exit · IST",stamp(t.closed)],["Simulated sell",cash(t.sell)],["Exit bid",cash(t.exit_bid)],["Fees",cash(t.costs)],
    ["Net P&L",cash(t.net)],["Return",units(t.R)],["Exit or status",t.exit_reason||t.status],["Signal valid until",stamp(t.expires)]
  ];
  return <article className="page-card li-detail">
    <div className="li-line"><b>{t.symbol} · {t.direction}</b><span>{t.version} / {t.strategy} / {t.condition}</span></div>
    <p>{t.reason} {t.block}</p>
    <dl>{fields.map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v??"—"}</dd></div>)}</dl>
    {audit&&<>
      <h3>Fill reconciliation</h3>
      <p>({cash(t.sell)} − {cash(t.buy)}) × {t.quantity} = {cash(audit.gross)} gross · Less {cash(t.costs)} fees · Recorded net {cash(t.net)}</p>
      {audit.matches?<strong className="gain">Matches journal to the paise</strong>:<strong className="loss" role="alert">Check fill prices, quantity and costs. Net differs from the journal.</strong>}
      {!!audit.overrun&&<p>Loss beyond initial stop risk {cash(audit.overrun)}. This compares with the trade’s initial risk, separate from the account risk limit.</p>}
    </>}
    <h3>Lesson</h3><p>{t.lesson}</p>
    <h3>Historical evidence at signal time</h3>
    <p>{t.prior_count} prior matches · {t.prior_wins} wins · {t.prior_stops} stops · Mean {units(t.prior_mean_R)}</p>
    <p>{t.validation} · {t.tests} forward tests · Mean absolute error {units(t.model_mae_R)} vs {units(t.baseline_mae_R)} for the version.</p>
    <small>Same version, strategy, direction and regime. Only outcomes closed before the signal day count. Minimum {book.minimum} matches, then {book.minimum} later outcomes.</small>
    {examples.map(({day,x})=><button className="li-link" key={x.id} onClick={()=>jump(day,x.id)}>{day} · {x.symbol} · {x.exit_reason} · {cash(x.net)} ↗</button>)}
    <p><small>Signal ID · {t.id}</small></p>
  </article>;
}

export function Intelligence({data}:{data:HistoryData}){
  const [mode,setMode]=useState<"active"|"shadow">("active");
  const [date,setDate]=useState("");
  const [strategy,setStrategy]=useState("");
  const [picked,setPicked]=useState("");
  const book=data.books[mode], sessions=book?.sessions??[];
  const days=sessions.filter(s=>!date||s.day===date);
  const all=days.flatMap(s=>s.items.map(t=>({day:s.day,t})));
  const rows=all.filter(({t})=>!strategy||t.strategy===strategy);
  const trades=rows.map(r=>r.t);
  const selected=rows.find(r=>r.day+r.t.id===picked)??rows[0];
  const stats=performance(trades);
  const groups=Array.from(new Set(trades.map(t=>t.strategy))).map(name=>({name,...performance(trades.filter(t=>t.strategy===name))}));
  const daily=days.map(d=>({day:d.day,...performance(d.items.filter(t=>!strategy||t.strategy===strategy))}));
  const scale=Math.max(1,...daily.map(s=>Math.abs(s.net)));
  const jump=(day:string,id="")=>{setDate(day);setStrategy("");setPicked(day+id);};
  const p=mode==="active"?data.proposal:null;
  const stale=book && Date.now()-Date.parse(book.checked)>90000;
  return <div className="page-stack li">
    <section className="li-line page-card">
      <a href="/quant">Quant Research ↗</a><div className="li-tabs">{(["active","shadow"] as const).map(k=>
        <button key={k} aria-pressed={mode===k} onClick={()=>{setMode(k);jump("");}}>
          {k==="active"?data.version+" · Active":"weekly-v2 · Shadow"}</button>)}</div>
      <label>Session <select value={date} onChange={e=>jump(e.target.value)}><option value="">All dates</option>
        {sessions.map(s=><option key={s.day}>{s.day}</option>)}</select></label>
      <label>Strategy <select value={strategy} onChange={e=>{setStrategy(e.target.value);setPicked("");}}>
        <option value="">All strategies</option>{Array.from(new Set(all.map(r=>r.t.strategy))).map(k=><option key={k}>{k}</option>)}</select></label>
      <small>Paper only · {data.risk_pct}% debit cap<br/>Updated {stamp(book?.checked)} IST</small>
    </section>
    {stale&&<p role="alert">Learning data is delayed. Check Auto Paper before relying on the latest records.</p>}
    {!book||!sessions.length?<div className="page-card">Waiting for {mode} learning history. Check Auto Paper for service status.</div>:<>
    <div className="stat-grid">
      {[
        ["Realized net",cash(stats.net),"After "+cash(stats.fees)+" fees",tone(stats.net)],
        ["Win rate",rate(stats.wins,stats.n),`Wins ${stats.wins} · Losses ${stats.losses} · Exits ${stats.n}`],
        ["Expectancy",cash(stats.expectancy),"Per closed trade"],
        ["Max drawdown",stats.n?cash(stats.drawdown):"—","From peak realized P&L"]
      ].map(([label,value,note,color])=><div className="stat-tile" key={label}><span>{label}</span><strong className={color}>{value}</strong><small>{note}</small></div>)}
    </div>
    <div className="li-grid">
      <section className="page-card"><h2>Daily net · IST</h2>
        <div className="li-days">{daily.map(d=><button key={d.day} onClick={()=>jump(d.day)} title="Show this session and all its strategies">
          {d.day}<span><i style={{width:Math.abs(d.net)*50/scale+"%",[d.net<0?"right":"left"]:"50%",background:d.net<0?"#fc8999":"#52dbb5"}}/></span>
          <b className={tone(d.net)}>{d.n?cash(d.net):"No exits"}</b></button>)}</div>
        <small>Select a date to inspect its journal. Missing sessions are excluded.</small>
      </section>
      <section className="page-card"><h2>Strategy performance</h2>
        {!groups.length&&<p>No setups recorded for this selection.</p>}
        {groups.map(g=><div key={g.name} className="li-group">
          <div className="li-line"><b>{g.name} · Exits {g.n}</b><span>Win rate {rate(g.wins,g.n)}</span><b className={tone(g.net)}>{cash(g.net)}</b></div>
          <div className="li-track"><i style={{width:g.n?rate(g.wins,g.n):"0%",display:g.n?"block":"none"}}/></div>
          <small>Avg win {cash(g.avgWin)} · Avg loss {cash(g.avgLoss)} · Expectancy {cash(g.expectancy)}</small>
        </div>)}
        <small>Books are separate. Check coverage before comparing different start times.</small>
      </section>
    </div>
    <section className="page-card">
      <h2>AI recommendations · Research only</h2>
      {stats.n===0?<p>No closed outcomes for this selection. Verify feed coverage before evaluating performance.</p>:
        <p>{trades.filter(t=>t.status==="CLOSED"&&(t.R??0)<-1).length} of {stats.n} closed trades lost more than 1R. {trades.some(t=>t.status==="CLOSED"&&(t.R??0)<-1)?
          "Review exit bids, simulated slippage and fees before testing tighter stops.":"Keep collecting outcomes across regimes."}</p>}
      {p?<><div className="li-line"><b>Full active history · {p.parent} → {p.version} · Score floor {p.score}</b>
        <span className="li-chip">{p.validated?"Validated for review":"Keep current policy"}</span></div>
        <p>{p.reason} Training {p.train.n}/{p.minimum} · Retained holdout {p.candidate.n}/{p.minimum} · {p.test_from==="9999"?"Awaiting later sessions":"Holdout from "+p.test_from}</p>
        {p.baseline.n>0&&<p>Holdout net {cash(p.baseline.net)} → {cash(p.candidate.net)} · Expectancy {cash(p.baseline.expectancy)} → {cash(p.candidate.expectancy)} · Drawdown {cash(p.baseline.drawdown)} → {cash(p.candidate.drawdown)}</p>}</>:
        <p>{mode==="shadow"?"Shadow observations are for comparison only.":"Waiting for a scored proposal."}</p>}
      <small>Local statistical model and rule checks. Proposals require sufficient samples, positive and improved net, higher expectancy and no worse drawdown. No automatic changes.</small>
    </section>
    {date&&days[0]&&<details className="page-card"><summary>Session analysis · {date} · {days[0].data_alerts} data alerts</summary>
      <p>{days[0].briefings.pre??"Opening report unavailable."}</p><p>{days[0].briefings.post??"No closing report recorded."}</p></details>}
    <div className="li-grid li-journal">
      <section className="page-card"><h2>Journal · {rows.length} records</h2>
        {!rows.length&&<p>No recorded trades or signals for this selection.</p>}
        {rows.map(({day,t})=><button className="li-row" key={day+t.id} aria-pressed={selected?.day===day&&selected.t.id===t.id}
          onClick={()=>setPicked(day+t.id)}>
          <small>{day} · {t.strategy} · {t.exit_reason||t.status}</small>
          <span className="li-line"><b>{t.symbol}</b><b className={tone(t.net??0)}>{cash(t.net)}</b></span></button>)}
      </section>
      {selected&&<Evidence t={selected.t} book={book} jump={jump}/>}
    </div>
    </>}
  </div>;
}

export function IntelligencePage(){
  const [data,setData]=useState<HistoryData>();
  const [error,setError]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();
    let timer:number;
    async function refresh(){
      try{
        const r=await fetch("/_desktop/learning",{cache:"no-store",signal:controller.signal});
        if(!r.ok)throw Error();
        const next=await r.json();
        if(!controller.signal.aborted){setData(next);setError(false);}
      }catch{if(!controller.signal.aborted)setError(true);}
      finally{if(!controller.signal.aborted)timer=window.setTimeout(refresh,30000);}
    }
    refresh();
    return ()=>{controller.abort();clearTimeout(timer);};
  },[]);
  return <>{error&&<p role="alert">History unavailable. Any visible results are from the last successful refresh. Retrying in 30 seconds.</p>}
    {data?<Intelligence data={data}/>:!error&&<p>Loading local paper journals…</p>}</>;
}
