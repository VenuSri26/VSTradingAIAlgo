# Research skills

Use Quant Research for the inventory and [tracker](ADVANCED_QUANT_IMPLEMENTATION_TRACKER.md) for status. Invoke the offline [batch](BACKTESTING_GUIDE.md) for archive paths. To exercise individual adapters offline run the listed test from backend with python -m pytest tests/test_quant_advanced.py -k NAME. Fixtures have no market authority. No per-skill switch can activate a trading strategy.

|ID|Skill|Approach|Test name|Evidence required before use|
|---|---|---|---|---|
|F01|Quantitative strategies|Weekly replay, channel and EMA study|live_path_no_orders_or_duplicate|Recurrent triggers and matched option histories|
|F02|Risk management|Desktop screen and fill veto|budget|Lot-aware stop risk and daily count on restart|
|F03|Regime detection|Trailing efficiency and volatility|fixture_context|Test stability on independent regimes|
|F04|Walk-forward and backtesting|Queued weekly replay and paired fold metrics|purging|Overlapping event intervals and locked holdout|
|F05|Options chain and Greeks|Greeks scenario adapter|fixture_surface|Synchronized chain snapshots and expiry clocks|
|F06|Market structure|Opening and channel structure|live_path_no_orders_or_duplicate|Forward structural break attribution|
|F07|Order flow and liquidity|Depth and volume proxies|quote_checks|Historical depth and trade direction|
|F08|ML predictions|Chronological ridge meta-model|forecast_abstention|Option outcomes for calibration|
|F09|Agent consensus|Source family veto|agents_and_missing_data|Independent evidence and disagreement validation|
|F10|Automated monitoring|Paper book and restart recovery|trigger_then_disconnect|Longer forward evidence and partial fill recovery|
|A01|Meta-labeling and triple barriers|Stop-first barriers and option labels|target_stop_timeout|Independent target, stop and timeout events|
|A02|Expected value|Net scenario distribution and downside|forecast_abstention|Conditional net distributions after fills|
|A03|Gamma positioning|Opposite gamma scenarios and OI walls|fixture_surface|Timestamped OI and positioning scenarios|
|A04|Adaptive strategy selection|Prior regime bounds and abstention|finite_lab|Regime-specific performance and drift|
|A05|Microstructure|Top-of-book microprice and imbalance|quote_checks|Historical L2 depth and signed prints|
|A06|Bayesian probability|Beta win intervals and Dirichlet class priors|finite_lab|Independent outcome counts|
|A07|Volatility surface|Per-strike IV and vertical consistency screens|fixture_surface|Synchronous multi-expiry prices and rates|
|A08|Purged validation and CPCV|Purging, embargo and combinatorial folds|purging|Event-end purging, embargo and trial correction|
|A09|Dynamic risk budgeting|Downward-only sizing and tail losses|fixture_context|Tail loss and drawdown stress history|
|A10|Market internals|Point-in-time constituent adapter|fixture_context|Dated constituent universes and weights|
|A11|Statistical arbitrage|Pair residual and half-life adapter|fixture_context|Aligned related instruments|
|A12|Change points|Two-sided CUSUM on daily returns|fixture_context|Sequential drift thresholds and delays|
|A13|Ensemble and stacking|Fixed shrinkage ensemble versus prior|forecast_abstention|Enough independent folds for calibration|
|A14|Uncertainty|Residual quantiles, range checks, abstention|forecast_abstention|Chronological residuals and shift monitoring|
|A15|Reinforcement learning|Offline contextual skip versus accept|finite_lab|Independent action rewards and execution costs|
|A16|Genetic optimization|Two-generation constrained score search|finite_lab|Finite trial budget and sealed sample|
|A17|Causal analysis|Exact-stratum event contrasts|finite_lab|Dated event and confounder panel|
|A18|Execution and slippage|Queued fills and friction shocks|finite_lab|Realistic spread, depth and latency history|
|A19|Autonomous research|Finite batch and local SQLite trial registry|registry_and_invalid_inputs|Dataset provenance and bounded comparisons|
|A20|Adversarial simulation|Gap, depth, cost, stale and restart scenarios|limits_across_sessions_and_restart|Combined failure injection and recovery times|
