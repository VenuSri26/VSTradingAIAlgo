import {useEffect,useState} from "react";
import {skills} from "./quantSkills";
import "./Intelligence.css";
import "./QuantStudy.css";
import {Opportunities} from "./Opportunities";

type Result = {triggers:number;trades:number;wins:number;net:number;cost:number;double_cost:number;
  drawdown:number;expectancy:number|null;profit_factor:number|null;sharpe:number|null;
  daily_ci:number[]|null;equity:number[];reasons:Record<string,number>;outcomes:Record<string,number>;
  periods:Record<string,number>;bootstrap_p05:number;es95:number;stop_overruns:number;
  stress:{cost_multiple:number;stop_gap_pct:number;net:number;worst:number|null}[];
  model_reasons:Record<string,number>;decisions:Record<string,number>;adaptive:{strategy:string;regime:string;n:number;state:string}[];
  forward:{train:number;test:number;net:number}[];cpcv:unknown[];purged:unknown[]};
type Study={id:string;source:string;seconds:number;cases:{capital:number;spread:number;dates:string[];
  limits:{lot:number;minimum:number|null;eligible:number}[];results:Record<string,Result>}[]};
type Desk={phase:string;version:string;orders:boolean;ready:boolean;message:string;screen_day?:string;
  screens?:Record<string,{reasons:Record<string,number>;ranked:string[]}>;
  limits?:{planned_pct:number;count:number;loss_pct:number;min_rr:number};risk_pct:number;
  stream:{checked?:string;healthy:boolean;quotes:Record<string,number>}};
const money=(n:number|null)=>n==null?"—":n.toLocaleString("en-IN",{style:"currency",currency:"INR"});
const names:Record<string,string>={baseline:"Original weekly-v1",foundation:"1% planned cap",expanded:"Cap + channel & pullback",tight:"Expanded · 10% stop",vol:"Expanded · ATR proxy stop"};

export function StudyView({study}:{study:Study}){
  const [capital,cap]=useState(100000);
  const [spread,bps]=useState(10);
  const [variant,pick]=useState("expanded");
  const sample=study.cases.find(c=>c.capital===capital&&c.spread===spread);
  if(!sample)return <p>Scenario unavailable.</p>;
  const r=sample.results[variant];
  const e=[0,...r.equity],lo=Math.min(...e),hi=Math.max(...e);
  const y=(v:number)=>94-86*(v-lo)/(hi-lo||1);
  return <>
    <section className="page-card">
      <div className="li-line"><h2>Strategy lab · Historical simulation</h2>
        <label>Capital <select value={capital} onChange={a=>cap(Number(a.target.value))}>{[10000,100000].map(c=><option key={c} value={c}>{money(c)}</option>)}</select></label>
        <label>Half-spread <select value={spread} onChange={a=>{bps(Number(a.target.value));pick("expanded");}}>
          {[5,10,20].map(v=><option key={v} value={v}>{v} bps</option>)}</select></label>
      </div>
      <p>{sample.dates.length} paired sessions · {sample.dates[0]} to {sample.dates[sample.dates.length-1]} · Minute OHLCV proxy · One lot · 25% volume cap</p>
      <small>Prior studies used these dates. Click a scenario for rejection counts, risk and validation. The legacy baseline uses only the 5% premium cap for sizing. New variants also limit planned loss to 1%.</small>
      <div className="qs-scroll"><table><thead><tr>{["Scenario","Setups","Fills","Wins","Net","Costs","Mean net","Drawdown","Double costs"].map(k=><th key={k}>{k}</th>)}</tr></thead>
        <tbody>{Object.entries(sample.results).map(([name,v])=><tr key={name}>
          <td><button aria-pressed={variant===name} onClick={()=>pick(name)}>{names[name]}</button></td>
          <td>{v.triggers}</td><td>{v.trades}</td><td>{v.wins}</td><td className={v.net<0?"loss":"gain"}>{money(v.net)}</td>
          <td>{money(v.cost)}</td><td>{money(v.expectancy)}</td><td>{money(v.drawdown)}</td><td>{money(v.double_cost)}</td>
        </tr>)}</tbody></table></div>
      <div className="li-line"><b>{names[variant]}</b><span className="li-chip">Experimental · No promotion</span></div>
      <svg viewBox="0 0 700 104" role="img" aria-label="Cumulative simulated net by trading session">
        <line x1="0" x2="700" y1={y(0)} y2={y(0)} stroke="#686881" strokeDasharray="5 4"/>
        <polyline points={e.map((v,i)=>[i*700/(e.length-1),y(v)].join(",")).join(" ")} fill="none" stroke="#9f95ff" strokeWidth="2"/>
      </svg>
      <small>Cumulative net · Low {money(lo)} · High {money(hi)} · 2025 {money(r.periods["2025"])} · 2026 {money(r.periods["2026"])}</small>
    </section>
    <div className="li-grid">
      <section className="page-card"><h2>Why trades did not qualify</h2>
        <p>Contract checks · First failed rule per option</p>
        {Object.entries(r.reasons).sort((a,b)=>b[1]-a[1]).map(([k,n])=><div className="qs-reason" key={k}>
          <span>{k.replace(/_/g," ")}</span><meter min={0} max={Math.max(...Object.values(r.reasons))} value={n}/><b>{n}</b></div>)}
        <p>Setup outcomes</p>{Object.entries(r.outcomes).map(([k,v])=><small key={k}>{k} {v}　</small>)}
        <h3>Feasibility · Original 20% stop</h3>
        {sample.limits.map(l=><p key={l.lot}>{l.lot} units · {l.minimum===null?"No price meets debit and costs":"Minimum planned loss "+money(l.minimum)} · {l.eligible} price ticks within {money(capital*.01)}</p>)}
      </section>
      <section className="page-card"><h2>Risk and statistical evidence</h2>
        <p>Daily mean interval {r.daily_ci?r.daily_ci.map(money).join(" to "):"unavailable"} · Daily ES 95% {money(r.es95)}</p>
        <small>Approximate 95% family intervals across 11 variants per capital. Sparse or dependent observations can invalidate estimates.</small>
        <p>Profit factor {r.profit_factor?.toFixed(2)??"—"} · Annualized Sharpe {r.sharpe?.toFixed(2)??"—"} · Stop risk overruns {r.stop_overruns}</p>
        <p>Session bootstrap 5th percentile {money(r.bootstrap_p05)} · 1,000 resamples</p>
        <details><summary>Stress scenarios · Fixed fills</summary>{r.stress.map((s,i)=><p key={i}>{s.cost_multiple}× costs · {s.stop_gap_pct}% stop gap · {money(s.net)} net · Worst {money(s.worst)}</p>)}</details>
        <details><summary>{r.purged.length} purged folds · {r.cpcv.length} CPCV combinations · {r.forward.length} forward splits</summary>
          <p>Fixed-rule observations only. One-session embargo. No model selection on these folds.</p>
          {r.forward.map((f,i)=><p key={i}>{f.train} training days → {f.test} evaluation days · {money(f.net)}</p>)}</details>
      </section>
    </div>
    <section className="page-card"><h2>Research decision · NO_TRADE</h2>
      <p>Historical fills above are counterfactual strategy results. The advanced model has insufficient evidence to authorize any entry.</p>
      {Object.entries(r.model_reasons).map(([k,v])=><p key={k}>{k.replace(/_/g," ")} · {v}</p>)}
      <details><summary>Regime evidence and experiment lineage</summary>
        {r.adaptive.map(x=><p key={x.regime+x.strategy}>{x.strategy} · {x.regime} · {x.n} prior sessions · {x.state}</p>)}
        <p>Experiment {study.id}</p><p>Source manifest {study.source}</p><p>Archive processing {study.seconds.toFixed(1)} seconds</p>
      </details>
    </section>
  </>;
}

export function QuantStudy(){
  const [report,set]=useState<Study>();
  const [missing,failed]=useState(false);
  const [desk,update]=useState<Desk>();
  const [filter,search]=useState("");
  useEffect(()=>{
    const ctl=new AbortController();
    async function get(path:string){
      const r=await fetch("/_desktop/"+path,{cache:"no-store",signal:ctl.signal});
      if(!r.ok)throw Error();
      return r.json();
    }
    get("quant").then(set).catch(()=>failed(true));
    let timer:number;
    const poll=()=>get("paper").then(update).catch(()=>update(undefined)).finally(()=>{
      if(!ctl.signal.aborted)timer=window.setTimeout(poll,15000);
    });
    poll();
    return ()=>{ctl.abort();clearTimeout(timer);};
  },[]);
  return <main className="page-stack li qs">
    <Opportunities/>
    <section className="page-card"><div className="li-line"><h2>Paper risk controls</h2><a href="/learning">Inspect journal ↗</a></div>
      {desk?.limits?<><p>{desk.version} · {desk.phase} · {desk.message} · {desk.orders?"ORDER FLAG ALERT":"Orders off"}</p>
        <p>{desk.risk_pct}% maximum premium · {desk.limits.planned_pct}% planned loss · {desk.limits.loss_pct}% daily loss · {desk.limits.count} fills/day · Minimum {desk.limits.min_rr}R</p>
        <details><summary>First screen per evaluated bar · {desk.screen_day??"Awaiting data"}</summary>
        <small>Healthy evaluations only. The first snapshot can differ from later signals in the same window.</small>
        {Object.entries(desk.screens??{}).reverse().map(([at,s])=><p key={at}>{at.slice(11,19)} IST · {s.ranked.length} ranked · {Object.entries(s.reasons).map(([k,v])=>k+" "+v).join(" / ")}</p>)}</details></>:<p>Waiting for updated local desk status.</p>}
    </section>
    {report?<StudyView study={report}/>:<p>{missing?"Offline report unavailable. Run the local quant study or verify the desktop version.":"Reading research archive…"}</p>}
    <section className="page-card"><div className="li-line"><h2>Trading skills · {skills.length}</h2>
      <input aria-label="Search skills" value={filter} onChange={e=>search(e.target.value)} placeholder="Filter by name, ID or status"/></div>
      <p>Engineering inventory · No advanced skill is approved for live trading. Performance contribution remains unproven.</p>
      {skills.filter(x=>[x.name,x.id,x.status].join(" ").toLowerCase().includes(filter.toLowerCase())).map(x=>
        <details key={x.id}><summary>{x.id} · {x.name} · {x.status}</summary>
          <p>{x.implementation} · Phase {x.phase} · {x.reuse}</p><small>{x.requirements}. {x.next}</small></details>)}
    </section>
  </main>;
}
