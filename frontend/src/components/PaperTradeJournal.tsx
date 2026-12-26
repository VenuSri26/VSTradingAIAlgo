import { useEffect, useState } from "react";
import { PageCard } from "./PageCard";
import { api } from "../services/api";
import type { PaperJournalRow } from "../types/operations";

const number = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
const money = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
const eventClock = new Intl.DateTimeFormat("en-IN", {
  timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
});
const numberText = (value: number | null, suffix = "") => value == null ? "—" : `${number.format(value)}${suffix}`;
const moneyText = (value: number | null | undefined) => value == null ? "—" : money.format(value);

type JournalSource = "recorded" | "backtest";

export function PaperTradeJournal() {
  const [journalSource, setJournalSource] = useState<JournalSource>("recorded");
  const [journal, setJournal] = useState<{ source: JournalSource; rows?: PaperJournalRow[]; error?: string } | null>(null);

  useEffect(() => {
    let current = true;
    api.getPaperJournal(journalSource)
      .then(({ rows }) => { if (current) setJournal({ source: journalSource, rows }); })
      .catch((reason) => { if (current) setJournal({ source: journalSource, error: String(reason) }); });
    return () => { current = false; };
  }, [journalSource]);

  const currentJournal = journal?.source === journalSource ? journal : null;
  const backtestView = journalSource === "backtest";

  return (
    <PageCard title="Paper Trade Journal" accent="#7c6ff7">
      <div className="journal-tabs" aria-label="Journal records">
        <button type="button" className="action-button" aria-pressed={!backtestView} onClick={() => setJournalSource("recorded")}>Recorded</button>
        <button type="button" className="action-button" aria-pressed={backtestView} onClick={() => setJournalSource("backtest")}>Backtests</button>
      </div>
      {currentJournal?.error ? <div className="error-box">{currentJournal.error}</div> : null}
      <p className="muted-text">{backtestView
        ? "Event times are in IST. Backtest P&L includes modeled slippage and fees. Unrecorded quotes and IV are blank."
        : "Event times are in IST. Quotes come from the decision snapshot. P&L is from the paper ledger."}</p>
      <div className="table-scroll">
        <table className="data-table paper-journal">
          <thead><tr><th>Date</th><th>Prior high/low/close</th><th>Opening gap</th><th>Event time</th>
            <th>CE/PE/no-trade trigger</th><th>Strike &amp; expiry</th><th>Bid/ask &amp; IV</th>
            <th>Invalidation</th><th>Planned ₹ loss</th><th>{backtestView ? "Simulated ₹ P&L after costs" : "Actual ₹ P&L after costs"}</th></tr></thead>
          <tbody>
            {!currentJournal?.rows?.length ? (
              <tr><td colSpan={10} className="empty-cell">{currentJournal?.error ? "Journal unavailable." : currentJournal ? "No journal entries yet." : "Loading journal…"}</td></tr>
            ) : currentJournal.rows.map((row) => {
              const simulated = row.source === "backtest";
              const pnl = simulated ? row.simulated_pnl_rupees : row.net_pnl_rupees;
              const quoteText = simulated && row.bid == null && row.ask == null && row.iv_pct == null ? ""
                : `${numberText(row.bid)} / ${numberText(row.ask)} / ${numberText(row.iv_pct, "%")}`;
              return (
              <tr key={row.id}>
                <td>{row.date}{simulated ? <small className="journal-row-source">Backtest</small> : null}</td>
                <td>{[row.prior_high, row.prior_low, row.prior_close].map((value) => numberText(value)).join(" / ")}</td>
                <td>{numberText(row.opening_gap_points, " pts")}</td>
                <td>{row.event_time ? eventClock.format(new Date(row.event_time)) : "—"}</td>
                <td className="journal-notes">{row.decision === "NO_TRADE" ? "No trade" : row.decision}{row.trigger ? ` · ${row.trigger}` : ""}</td>
                <td>{numberText(row.strike)} / {row.expiry ?? "—"}</td>
                <td>{quoteText}</td>
                <td className="journal-notes">{row.invalidation ?? "—"}</td>
                <td>{moneyText(row.planned_loss_rupees)}</td>
                <td className={pnl == null ? undefined : pnl < 0 ? "negative" : "positive"}>{moneyText(pnl)}</td>
              </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </PageCard>
  );
}
