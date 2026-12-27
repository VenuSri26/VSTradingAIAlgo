import { useEffect, useState } from "react";
import { PageCard } from "../components/PageCard";

type Status = {
  login: {configured:boolean;result:string};
  market: {connected:boolean; fresh:boolean; market_open:boolean; reason:string|null; oldest_quote:string|null};
};

const messages:Record<string,string> = {
  port: "Port 8000 is busy. Close the other callback listener and retry.",
  invalid: "Enter the API key and secret for your existing Kite Connect app.",
  denied: "Open Setup from VSTradingAI Local and try again.",
  failed: "Cannot start login. Check the local app configuration.",
  unmatched: "This callback did not match your browser session. Restart sign-in in this tab.",
  WAITING: "Complete sign-in in this browser within five minutes.",
  EXCHANGING: "Verifying the callback…",
  SAVED: "Session saved. The market data check runs automatically.",
  TIMEOUT: "Sign-in expired. Start again.",
  CANCELLED: "Sign-in cancelled or declined.",
  EXCHANGE_FAILED: "Kite did not accept the session exchange. Check the app settings and retry.",
  STORAGE_UNAVAILABLE: "Windows could not read or save the protected session. Check the Windows profile."
};

export function DesktopKite(){
  const [status,setStatus]=useState<Status|null>(null);
  const [edit,setEdit]=useState(false);
  const [error,setError]=useState(false);
  useEffect(()=>{
    let active=true;
    async function update(){
      try {
        const r=await fetch("/_desktop/status",{cache:"no-store"});
        if(!r.ok) throw Error();
        const data=await r.json();
        if(active){setStatus(data);setError(false);}
      } catch { if(active) setError(true); }
    }
    void update();
    const timer=window.setInterval(update,4000);
    return ()=>{active=false;window.clearInterval(timer);};
  },[]);
  const change=edit||!status?.login.configured;
  const msg=messages[new URLSearchParams(location.search).get("login")||status?.login.result||""];
  const market=status?.market;
  return <div className="page-stack">
    <PageCard title="Zerodha · Local market data" accent="#4ade80">
      <p>Use your existing Kite Connect subscription. Broker orders are disabled. Auto Paper simulates qualified entries while running.</p>
      {error && <p role="alert">The local server is unavailable. Reopen VSTradingAI Local.</p>}
      {msg && <p role="status">{msg}</p>}
      {status && !error && <form method="post" action="/_desktop/kite/start" autoComplete="off">
        {change && <>
          <p>Use the key and secret from your existing <a href="https://developers.kite.trade/apps" target="_blank" rel="noreferrer">Kite developer app</a>. Check its registered redirect URL.</p>
          <p><code>http://127.0.0.1:8000/zerodha/callback</code></p>
          <div className="form-grid">
            <label>Kite Connect API key<input name="key" type="password" autoComplete="off" required maxLength={128}/></label>
            <label>Kite Connect API secret<input name="secret" type="password" autoComplete="new-password" required maxLength={128}/></label>
          </div>
          <p>Windows protects the app settings and session under this account after successful login. Enter your password and two-factor code only on Zerodha’s site.</p>
        </>}
        <button className="action-button safe-action" type="submit" disabled={status.login.result==="EXCHANGING"}>Sign in with Zerodha</button>
        {status.login.configured && <button className="action-button" type="button" onClick={()=>setEdit(!edit)}>{edit?"Use saved app":"Change Kite app"}</button>}
      </form>}
    </PageCard>
    <PageCard title="Read-only checks">
      <div className="settings-list">
        <div><strong>Market data</strong><span>{error?"Unavailable":market?.connected?"Quotes received":"Awaiting verified quotes"}</span></div>
        <div><strong>Quote freshness</strong><span>{error?"Unavailable":market?.fresh?"Fresh":market?.reason?.replace(/_/g," ")||"Checking"}</span></div>
        <div><strong>Oldest exchange quote</strong><span>{!error&&market?.oldest_quote?new Date(market.oldest_quote).toLocaleString("en-IN",{timeZone:"Asia/Kolkata"})+" IST":"—"}</span></div>
        <div><strong>Live orders</strong><span>DISABLED</span></div>
      </div>
      <p>Check Auto Paper for the independent paper readiness checks. An accepted login alone does not establish quote freshness.</p>
    </PageCard>
  </div>;
}
