import {useEffect,useState} from "react";
import "./Opportunities.css";

type Quote={symbol:string;stamp:string;bid:number;ask:number;spread:number;pct:number;bid_qty:number;ask_qty:number};
type Row={bar:string;at:string;strategy:string;name:string;reason:string;quote:Quote|null;spot:number;
  side?:string;reference?:string;rejections?:Record<string,number>;paper?:{status:string;symbol:string;block?:string};
  contracts?:{quote:Quote|null;symbol:string;gate?:string;atp?:number;min_volume?:number}[];
  moves:Record<string,{stamp:string;change:number;bid:number}|null>};
type Report={day:string;days:string[];health:{state:string;at?:string};rows:Row[]};
const clock=(s:string)=>s.slice(11,19);
const pretty=(s:string)=>s.replace(/_/g," ");
const cash=(v:number)=>v.toFixed(2);

export function OpportunityView({data,choose}:{data:Report;choose:(s:string)=>void}){
  const [tab,setTab]=useState("");
  const [focus,pick]=useState("");
  const setups=data.rows.filter(x=>x.strategy!=="Market"&&x.strategy!=="Screen");
  const screens=data.rows.filter(x=>x.strategy==="Screen");
  const atm=data.rows.filter(x=>x.strategy==="Market");
  const current=tab||(setups.length?"Setups":"ATM quotes");
  const rows=current==="ATM quotes"?atm:current==="Setups"?setups:setups.filter(x=>x.strategy===current);
  const selected=rows.find(r=>r.bar+r.name===focus)??rows[0];
  const now=data.health.at;
  const stale=now&&Date.now()-Date.parse(now)>30000;
  return <section className="page-card opp">
    <div className="li-line"><h2>Live opportunity monitor</h2>
      <span className="li-chip">{stale?"STALE":pretty(data.health.state)} · {now?clock(now)+" IST":"Waiting"}</span>
      <select aria-label="Observation date" value={data.day} onChange={e=>choose(e.target.value)}>
        {[...new Set([data.day,...data.days,...(now?[now.slice(0,10)]:[])])].sort().reverse().map(d=><option key={d}>{d}</option>)}
      </select></div>
    <p>Zerodha · Read only · {screens.length} bars screened · {setups.length} setups · {setups.filter(r=>r.reason==="SCREEN_PASSED").length} passed the first screen</p>
    {screens.length>0&&<p>Last screen {clock(screens[0].bar)} IST · {screens[0].reason==="NO_SETUP"?"No weekly-v1 or Pullback v2 setup": "Setup detected"} · Nifty {cash(screens[0].spot)}</p>}
    <div className="opp-tabs">{["Setups","weekly-v1","Pullback v2","ATM quotes"].map(t=>
      <button type="button" key={t} aria-pressed={current===t} onClick={()=>{setTab(t);pick("")}}>{t}</button>)}</div>
    {!rows.length?<p>{screens.length?"No matching setups recorded. Open ATM quotes for the measured spreads.":"Waiting for a fresh completed three-minute bar during market hours."}</p>:
      <div className="qs-scroll"><table><thead><tr>{["Bar IST","Strategy","Contract","Bid","Ask","Spread","First screen","+1m","+5m","+15m"].map(h=><th key={h}>{h}</th>)}</tr></thead>
      <tbody>{rows.map(r=><tr key={r.bar+r.name} className={selected===r?"opp-active":""}>
        <td><button type="button" onClick={()=>pick(r.bar+r.name)}>{clock(r.bar)}</button></td>
        <td>{r.strategy}{r.strategy==="weekly-v1"?" · "+r.name:""}</td>
        <td>{r.quote?.symbol??"No valid book"}</td><td>{r.quote?cash(r.quote.bid):"—"}</td><td>{r.quote?cash(r.quote.ask):"—"}</td>
        <td>{r.quote?cash(r.quote.spread)+" · "+r.quote.pct+"%":"—"}</td>
        <td>{pretty(r.reason)}</td>
        {[1,5,15].map(n=>{const m=r.moves[n];return <td key={n} title={m?clock(m.stamp)+" bid "+cash(m.bid):""} className={m?m.change<0?"loss":"gain":""}>
          {!r.quote?"—":m===null?"Gap":m?(m.change>0?"+":"")+cash(m.change):"Pending"}</td>})}</tr>)}</tbody></table></div>}
    {selected&&<div className="opp-detail">
      <b>{selected.quote?.symbol??selected.side} · {selected.reference??"ATM"} · observed {clock(selected.at)} IST · Nifty {cash(selected.spot)}</b>
      {selected.quote&&<p>Exchange {clock(selected.quote.stamp)} · Bid quantity {selected.quote.bid_qty} · Ask quantity {selected.quote.ask_qty}</p>}
      {selected.paper&&<p>Paper journal · {selected.paper.symbol} · {selected.paper.status} {selected.paper.block}</p>}
      {selected.rejections&&<p>{Object.entries(selected.rejections).map(([k,n])=>pretty(k)+" × "+n).join(" · ")||pretty(selected.reason)}</p>}
      {!!selected.contracts?.length&&<details><summary>Inspect {selected.contracts.length} scanned contracts</summary>
        {selected.contracts.map(q=><p key={q.symbol}>{q.symbol} · {q.quote?"Bid "+cash(q.quote.bid)+" / ask "+cash(q.quote.ask)+" · "+q.quote.pct+"%":"Missing or stale book"} {q.gate&&pretty(q.gate)} {q.atp&&" · Average "+cash(q.atp)+" · Minimum minute volume "+q.min_volume}</p>)}</details>}
    </div>}
    <small>Select a bar time for evidence. Moves show later bid minus initial ask in premium points, before fees and slippage. Rejected setups track a reference contract. Gaps mean no timely quote. Pullback v2 uses Kite average traded price and completed minute volume changes. No execution authority.</small>
  </section>;
}

export function Opportunities(){
  const [day,choose]=useState("");
  const [data,set]=useState<Report>();
  const [error,fail]=useState(false);
  useEffect(()=>{
    const ctl=new AbortController();
    let timer:number;
    async function poll(){
      try{
        const r=await fetch("/_desktop/opportunities?day="+encodeURIComponent(day),{cache:"no-store",signal:ctl.signal});
        if(!r.ok)throw Error();
        const value=await r.json();
        if(!ctl.signal.aborted){set(value);fail(false)}
      }catch{if(!ctl.signal.aborted)fail(true)}
      if(!ctl.signal.aborted)timer=window.setTimeout(poll,5000);
    }
    poll();
    return ()=>{ctl.abort();clearTimeout(timer)};
  },[day]);
  return error?<p>Opportunity feed unavailable. Retrying…</p>:data?<OpportunityView data={data} choose={choose}/>:<p>Reading local observations…</p>;
}
