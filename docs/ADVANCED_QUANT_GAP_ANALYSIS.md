# Advanced quant gap analysis

Baseline 1407be5 from origin/codex/quant-evidence-v79 (PR 11). The earlier future/v2 and develop-v2.9 remote refs are not deployment targets. Local daily-learning-desk contained the same tree. Inventory covered 482 tracked paths including 269 backend, 53 frontend, 12 scripts, 84 Markdown documents and eight workflows. Review focused on execution paths and their dependencies, not line-by-line certification. Untracked operator documents were excluded.

The local Windows launcher binds loopback and loads the protected Kite session. SharedMarket checks snapshots. Desktop Stream subscribes to ticks. Runtime passes them to PaperDesk and isolated ShadowDesk. Desktop login and supervisor checks are distinct from readiness. The React desktop mode and server workers use different execution paths. Do not enable the server trader to add desktop functionality. SQLite migrations 001–010 cover setups through backtest journal. Desk tables and shadow paper.db are separately initialized. Learning reads them and writes local CSVs. Broker orders must remain off.

Existing strategy families include opening range, confirmed trend, directional, retest, band reentry, failed breakout, EMA, channel, pullback and premium confirmation. Only trend and reentry feed the desk. First-event selection can discard subsequent entries. Shadow adds vetoes and reclaim exits. Research and execution use different cost conventions. Do not pool those outcomes. Several indicators share price evidence. The logistic research baseline labels index moves, not executable options. Agent vote magnitude is not a calibrated probability. Desk health can fail on a single incomplete chain snapshot. Reject causes before ranking are not in the journal. The 120-bar supervisor buffer omits the opening bars of a full 125-bar session.

Baseline on Windows in isolated mock mode passed 409 tests with one warning, two launcher tests, pip check and frontend research rendering. Local archive contains 58 Parquet files (201,823,550 bytes). Prior 10 bps half-spread summary spans 260 paired dates. At 100000 INR v1 had six fills and −25.11 net, v2 five and +4376.03. At 10000 neither filled. Both periods have been studied. No pristine test set. Only two forward dates have been reviewed. No evidence for deployment.

Defensive review found no tracked .env, PEM, key or DB suffixes. Retain host/origin restrictions, desktop order-route denial, no secrets in output, read-only datasets, local-only exports and protected CI. File-name inventory and pip check do not constitute a vulnerability scan. Reports and SQLite files contain private trade information. Keep out of version control and never serve arbitrary filesystem paths. No cloud changes.

|ID|Capability|Reuse|Baseline class|Gap|
|---|---|---|---|---|
|F01|Quantitative strategies|strategy_choice, weekly_filters|Partially implemented|Recurrent triggers and matched option histories|
|F02|Risk management|paper_desk, risk_replay|Requires improvement|Lot-aware stop risk and daily count on restart|
|F03|Regime detection|research_regime|Already implemented|Test stability on independent regimes|
|F04|Walk-forward and backtesting|strategy_validation, weekly_v2|Partially implemented|Overlapping event intervals and locked holdout|
|F05|Options chain and Greeks|greeks, broker_greeks_validation|Partially implemented|Synchronized chain snapshots and expiry clocks|
|F06|Market structure|agents/market_structure, weekly_confirmation|Partially implemented|Forward structural break attribution|
|F07|Order flow and liquidity|desktop_stream, agents/liquidity|Blocked by data|Historical depth and trade direction|
|F08|ML predictions|research_models|Experimental|Option outcomes for calibration|
|F09|Agent consensus|agents/debate, agent_registry|Requires improvement|Independent evidence and disagreement validation|
|F10|Automated monitoring|desktop_stream, paper_desk, shadow_desk|Already implemented|Longer forward evidence and partial fill recovery|
|A01|Meta-labeling and triple barriers|weekly_v2 queued exits|Partially implemented|Independent target, stop and timeout events|
|A02|Expected value|paper_learning, risk_replay|Partially implemented|Conditional net distributions after fills|
|A03|Gamma positioning|greeks, agents/options_agents|Blocked by data|Timestamped OI and positioning scenarios|
|A04|Adaptive strategy selection|strategy_choice, daily_learning|Experimental|Regime-specific performance and drift|
|A05|Microstructure|desktop_stream|Blocked by data|Historical L2 depth and signed prints|
|A06|Bayesian probability|daily_learning means only|Missing|Independent outcome counts|
|A07|Volatility surface|greeks|Blocked by data|Synchronous multi-expiry prices and rates|
|A08|Purged validation and CPCV|strategy_validation|Partially implemented|Event-end purging, embargo and trial correction|
|A09|Dynamic risk budgeting|risk_supervisor|Partially implemented|Tail loss and drawdown stress history|
|A10|Market internals|institutional flow UI|Blocked by data|Dated constituent universes and weights|
|A11|Statistical arbitrage|No paired study|Blocked by data|Aligned related instruments|
|A12|Change points|research_regime|Missing|Sequential drift thresholds and delays|
|A13|Ensemble and stacking|research_models|Experimental|Enough independent folds for calibration|
|A14|Uncertainty|strategy_validation|Missing|Chronological residuals and shift monitoring|
|A15|Reinforcement learning|No offline environment|Experimental|Independent action rewards and execution costs|
|A16|Genetic optimization|Fixed preset research|Experimental|Finite trial budget and sealed sample|
|A17|Causal analysis|No causal identification|Blocked by data|Dated event and confounder panel|
|A18|Execution and slippage|weekly_v2, paper_desk|Partially implemented|Realistic spread, depth and latency history|
|A19|Autonomous research|desk_evidence, daily_learning|Partially implemented|Dataset provenance and bounded comparisons|
|A20|Adversarial simulation|band_stress, desk_replay|Partially implemented|Combined failure injection and recovery times|
