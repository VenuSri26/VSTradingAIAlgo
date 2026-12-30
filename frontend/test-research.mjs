import { createServer } from "vite";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

const server = await createServer({optimizeDeps:{noDiscovery:true,include:[]},server:{middlewareMode:true, hmr:false}, appType:"custom"});
try {
  const {OpportunityView}=await server.ssrLoadModule("/src/pages/Opportunities.tsx");
  const stamp="2026-12-28T09:36:00+05:30";
  const monitor=renderToStaticMarkup(createElement(OpportunityView,{data:{day:stamp.slice(0,10),days:[],
    health:{state:"TRACKING"},rows:[{strategy:"Pullback v2",name:"nifty_pullback",bar:stamp,at:stamp,spot:24000,
    quote:{symbol:"TEST-CE",ask:68,bid:67,stamp,spread:1,pct:1.47},reason:"OPTION_FILTER",
    rejections:{VWAP:3},moves:{1:{stamp,bid:70,change:2},5:null}}]}}));
  for(const item of ["TEST-CE","VWAP × 3","1.47%","+2.00","Gap","Pending"])assert.ok(monitor.includes(item),item);
  const { StudyView } = await server.ssrLoadModule("/src/pages/QuantStudy.tsx");
  const example={triggers:3,trades:0,wins:0,net:0,cost:0,drawdown:0,double_cost:0,
    equity:[0,0],reasons:{LOT_BUDGET:3},outcomes:{SCREENED:3},periods:{},bootstrap_p05:0,
    stress:[],model_reasons:{NO_CONTRACT:3},forward:[],purged:[],cpcv:[],adaptive:[]};
  const study={cases:[{capital:100000,spread:10,dates:["2025-01-01","2025-01-02"],
    limits:[],results:{expanded:example}}],seconds:1};
  const view=renderToStaticMarkup(createElement(StudyView,{study}));
  assert.ok(view.includes("LOT BUDGET") && view.includes("NO_TRADE") && view.includes("No promotion"));
  const {performance:stats, Intelligence, reconcile} = await server.ssrLoadModule("/src/pages/Intelligence.tsx");
  const fill = {status:"CLOSED",buy:10,sell:8,quantity:20,net:-42,costs:2,initial_risk:40,
    id:"example",closed:"2026-11-02",strategy:"trend",prior_ids:"",lesson:"Check the spread."};
  assert.deepEqual(reconcile(fill),{gross:-40,matches:true,overrun:2});
  assert.equal(reconcile({...fill,net:-40}).matches,false);
  assert.equal(reconcile({...fill,status:"OPEN"}),null);
  assert.deepEqual(stats([fill,{...fill,closed:"2026-11-01",net:50},{status:"VETO",net:100}]),
    {n:2,net:8,drawdown:42,wins:1,losses:1,avgWin:50,avgLoss:-42,expectancy:4,fees:4});
  assert.equal(stats([]).expectancy,null);
  const active={minimum:30,sessions:[{day:"2026-11-02",items:[fill]}]};
  const shadow={sessions:[{day:"2026-11-02",items:[{...fill,symbol:"shadow-only"}]}]};
  const page=renderToStaticMarkup(createElement(Intelligence,{data:{books:{active,shadow},risk_pct:5}}));
  assert.ok(page.includes("Matches journal") && page.includes("Check the spread.") && !page.includes("shadow-only"));
  const {parseReport, ResearchComparison} = await server.ssrLoadModule("/src/components/ResearchComparison.tsx");
  const synthetic = {
    purpose:"RESEARCH_ONLY", qualification:"NO QUALIFIED STRATEGY", decision:"NO_TRADE",
    sessions:1, excluded:[], leaderboard:[{strategy:"nifty_opening_range", unresolved:[],
      common:{sessions:1, trades:0}, observations:[{session_date:"2026-12-01", status:"NO_SIGNAL"}]}]
  };
  const parse = data => parseReport(JSON.stringify(data));
  assert.throws(() => parse({...synthetic, decision:"BUY_CE"}));
  assert.throws(() => parse({...synthetic, sessions:2}));
  assert.throws(() => parse({...synthetic, leaderboard:[{...synthetic.leaderboard[0], strategy:"=bad"}]}));
  assert.throws(() => parse({...synthetic, quality:[{}]}));
  for (const report of [parse(synthetic), ...process.argv.slice(2).map(path => parseReport(readFileSync(path,"utf8")))]) {
    const html = renderToStaticMarkup(createElement(ResearchComparison, {initialReport:report}));
    assert.ok(html.includes("No qualified strategy") && html.includes("Export table CSV"));
    assert.ok(html.includes("Export filtered sessions JSON"));
    assert.ok(html.includes(report.leaderboard[0].observations[0].session_date));
    if (report.risk) {
      assert.ok(html.includes("Fixed capital"));
      if (report.risk.weekly) {
        assert.throws(() => parse({...report, risk:{...report.risk, risk_pct:5.1}}));
        if (report.risk.debit_cap) assert.ok(html.includes("Full premium plus estimated fees"));
      }
      if (report.leaderboard.every(r => r.paired.trades === 0)) {
        assert.ok(html.includes("No trades filled") && html.includes("Excluded by comparison only"));
        assert.ok(!html.includes("Profit factor"));
      } else assert.ok(html.includes("Paired baseline"));
    }
    const selected = report.leaderboard.find(row => row.strategy === (report.study === "rsi_early_2025" ? "nifty_band_reentry_rsi" : report.study ? "nifty_band_reentry_combined" : report.filters ? "nifty_opening_range_filtered" : "nifty_opening_range"));
    const metrics = report.risk ? selected.paired : selected.common;
    assert.ok(html.includes('aria-label="Backtest summary"'));
    if (metrics.trades && metrics.wins != null) {
      assert.ok(html.includes(new Intl.NumberFormat("en-IN", {maximumFractionDigits:2}).format(100*metrics.wins/metrics.trades)+"%"));
      assert.ok(html.includes(metrics.net.toLocaleString("en-IN", {style:"currency",currency:"INR"})));
    }
    if (report.study === "rsi_early_2025") {
      assert.ok(html.includes("RSI results by regime") && html.includes("band reentry rsi"));
      assert.throws(() => parse({...report, diagnostics:{}}));
    } else if (report.study) assert.ok(html.includes("Prior RSI") && html.includes("band reentry combined"));
    if (report.filters) assert.ok(html.includes("Filtered out") && html.includes("Min prior units"));
    console.log("Rendered research report with", report.sessions, "sessions");
  }
} finally {
  await server.close();
}
