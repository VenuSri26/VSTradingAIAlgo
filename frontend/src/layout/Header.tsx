import { useEffect, useState } from "react";
import type { AppPage } from "./AppLayout";
import { api } from "../services/api";
import type { VersionInfo } from "../types/operations";

const titles: Record<AppPage, { title: string; subtitle: string }> = {
  quant: { title: "Quant Research", subtitle: "Risk, strategy experiments and evidence" },
  overview: { title: "Market Overview", subtitle: "Multi-agent Nifty50 decision support" },
  "auto-paper": { title: "Autonomous Paper", subtitle: "V7.9 full-pipeline decisions, costs and journal" },
  trading: { title: "Trading Workspace", subtitle: "Trade setups, execution and monitoring" },
  portfolio: { title: "Paper Portfolio", subtitle: "Open positions, journal and performance" },
  analytics: { title: "Analytics", subtitle: "Session metrics and decision quality" },
  operations: { title: "Operations Console", subtitle: "Health, alerts and protected paper controls" },
  resilience: { title: "Operational Resilience", subtitle: "Restart recovery, persistence and safety status" },
  scenarios: { title: "Test Scenarios", subtitle: "Deterministic release and safety validation" },
  "live-intelligence": { title: "Live Intelligence", subtitle: "Broker data quality and option-chain readiness" },
  settings: { title: "Setup", subtitle: "Zerodha connection, paper capital and safety preferences" },
  risk: { title: "Risk Supervisor", subtitle: "Capital protection and execution controls" },
  replay: { title: "Decision Replay", subtitle: "Review historical AI decisions and outcomes" },
  agents: { title: "AI Agents", subtitle: "Multi-agent evidence, votes and explanations" },
  command: { title: "AI Command Center", subtitle: "Supervisor scoring, market regime and trade grading" },
  flow: { title: "Institutional Flow", subtitle: "Options, futures and FII/DII evidence quality" },
  strategy: { title: "Strategy Lab", subtitle: "Research, replay and validation workspace" },
  learning: import.meta.env.MODE === "desktop" ? { title: "Learning & Intelligence", subtitle: "Historical paper trades, lessons and model validation" } : { title: "AI Learning", subtitle: "Calibration, agent reliability and walk-forward research" },
  certification: { title: "Production Certification", subtitle: "Evidence gates for controlled deployment readiness" },
  production: { title: "Production", subtitle: "Live-data, security and execution readiness" },
};

const indiaTime = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Kolkata", hourCycle: "h23",
  hour: "2-digit", minute: "2-digit", second: "2-digit",
});
const indiaDate = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Kolkata", weekday: "short", day: "numeric", month: "short", year: "numeric",
});

function DashboardClock() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const tick = () => setNow(new Date());
    const timer = window.setInterval(tick, 1000);
    document.addEventListener("visibilitychange", tick);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", tick);
    };
  }, []);
  return (
    <time className="dashboard-clock" dateTime={now.toISOString()} title="Current India time from your device">
      <strong>{indiaTime.format(now)} IST</strong>
      <span>{indiaDate.format(now)}</span>
    </time>
  );
}

export function Header({ activePage }: { activePage: AppPage }) {
  const current = titles[activePage];
  const [feed, setFeed] = useState("CHECKING");
  const [sessionNote, setSessionNote] = useState("");
  useEffect(() => {
    if (import.meta.env.MODE !== "desktop") return;
    let active = true;
    async function update() {
      try {
        const response = await fetch("/_desktop/status", {cache: "no-store"});
        const {market} = await response.json();
        if (!active) return;
        setFeed(market.fresh ? "FRESH" : market.reason === "SESSION_MISSING" ? "SIGN IN VIA SETUP" : market.reason || "UNAVAILABLE");
        const notes = [];
        if (!market.connected && market.session?.same_windows_owner === false)
          notes.push("The local Kite session belongs to another Windows user.");
        if (!market.connected && market.session?.past_expiry_window)
          notes.push("Saved session is past its expected expiry.");
        setSessionNote(notes.join(" "));
      } catch {
        if (active) setFeed("UNAVAILABLE");
      }
    }
    void update();
    const timer = window.setInterval(update, 5000);
    return () => { active = false; clearInterval(timer); };
  }, []);
  const [version, setVersion] = useState<VersionInfo | null>(null);
  useEffect(() => {
    api.getVersion().then(setVersion).catch(() => undefined);
  }, []);
  return (
    <header className="top-header">
      <div><h1>{current.title}</h1><p>{sessionNote || current.subtitle}</p></div>
      <DashboardClock />
      <div className="header-badges">
        <span className={import.meta.env.MODE === "desktop" && feed !== "FRESH" ? "header-badge" : "header-badge safe"}>{import.meta.env.MODE === "desktop" ? "ZERODHA · " + feed.replace(/_/g, " ") + " · ORDERS OFF" : "AUTONOMOUS PAPER"}</span>
        <span className="header-badge">{version ? `v${version.version}` : "version loading"}</span>
        {version?.environment ? <span className="header-badge">{version.environment.toUpperCase()}</span> : null}
      </div>
    </header>
  );
}
