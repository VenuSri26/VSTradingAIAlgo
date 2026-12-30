export const skills = [
  {
    "id": "F01",
    "name": "Quantitative strategies",
    "reuse": "strategy_choice, weekly_filters",
    "phase": 1,
    "requirements": "Recurrent triggers and matched option histories",
    "status": "INTEGRATED",
    "implementation": "Weekly replay, channel and EMA study",
    "next": "First events only. Validate recurring entries separately."
  },
  {
    "id": "F02",
    "name": "Risk management",
    "reuse": "paper_desk, risk_replay",
    "phase": 1,
    "requirements": "Lot-aware stop risk and daily count on restart",
    "status": "TESTED",
    "implementation": "Desktop screen and fill veto",
    "next": "Measure slippage breaches over 60 sessions."
  },
  {
    "id": "F03",
    "name": "Regime detection",
    "reuse": "research_regime",
    "phase": 1,
    "requirements": "Test stability on independent regimes",
    "status": "TESTED",
    "implementation": "Trailing efficiency and volatility",
    "next": "Calibrate across separate market regimes."
  },
  {
    "id": "F04",
    "name": "Walk-forward and backtesting",
    "reuse": "strategy_validation, weekly_v2",
    "phase": 2,
    "requirements": "Overlapping event intervals and locked holdout",
    "status": "TESTED",
    "implementation": "Queued weekly replay and paired fold metrics",
    "next": "Reserve untouched dates before optimization."
  },
  {
    "id": "F05",
    "name": "Options chain and Greeks",
    "reuse": "greeks, broker_greeks_validation",
    "phase": 5,
    "requirements": "Synchronized chain snapshots and expiry clocks",
    "status": "EXPERIMENTAL",
    "implementation": "Greeks scenario adapter",
    "next": "Supply synchronized option quotes and verify sensitivities."
  },
  {
    "id": "F06",
    "name": "Market structure",
    "reuse": "agents/market_structure, weekly_confirmation",
    "phase": 4,
    "requirements": "Forward structural break attribution",
    "status": "INTEGRATED",
    "implementation": "Opening and channel structure",
    "next": "No independent attribution. Test repeated breaks."
  },
  {
    "id": "F07",
    "name": "Order flow and liquidity",
    "reuse": "desktop_stream, agents/liquidity",
    "phase": 4,
    "requirements": "Historical depth and trade direction",
    "status": "BLOCKED",
    "implementation": "Depth and volume proxies",
    "next": "Capture timestamped order books for historical replay."
  },
  {
    "id": "F08",
    "name": "ML predictions",
    "reuse": "research_models",
    "phase": 6,
    "requirements": "Option outcomes for calibration",
    "status": "EXPERIMENTAL",
    "implementation": "Chronological ridge meta-model",
    "next": "Collect sufficient per-strategy labeled days."
  },
  {
    "id": "F09",
    "name": "Agent consensus",
    "reuse": "agents/debate, agent_registry",
    "phase": 6,
    "requirements": "Independent evidence and disagreement validation",
    "status": "IN_PROGRESS",
    "implementation": "Source family veto",
    "next": "Map existing agents to independent evidence families."
  },
  {
    "id": "F10",
    "name": "Automated monitoring",
    "reuse": "desktop_stream, paper_desk, shadow_desk",
    "phase": 1,
    "requirements": "Longer forward evidence and partial fill recovery",
    "status": "TESTED",
    "implementation": "Paper book and restart recovery",
    "next": "Partial lots are rejected. Forward outage testing remains."
  },
  {
    "id": "A01",
    "name": "Meta-labeling and triple barriers",
    "reuse": "weekly_v2 queued exits",
    "phase": 3,
    "requirements": "Independent target, stop and timeout events",
    "status": "EXPERIMENTAL",
    "implementation": "Stop-first barriers and option labels",
    "next": "Insufficient three-class evidence. Test model lift."
  },
  {
    "id": "A02",
    "name": "Expected value",
    "reuse": "paper_learning, risk_replay",
    "phase": 3,
    "requirements": "Conditional net distributions after fills",
    "status": "EXPERIMENTAL",
    "implementation": "Net scenario distribution and downside",
    "next": "Estimate partial exit probabilities and execution uncertainty."
  },
  {
    "id": "A03",
    "name": "Gamma positioning",
    "reuse": "greeks, agents/options_agents",
    "phase": 5,
    "requirements": "Timestamped OI and positioning scenarios",
    "status": "BLOCKED",
    "implementation": "Opposite gamma scenarios and OI walls",
    "next": "Need observed OI history. Vanna, charm and flip remain open."
  },
  {
    "id": "A04",
    "name": "Adaptive strategy selection",
    "reuse": "strategy_choice, daily_learning",
    "phase": 4,
    "requirements": "Regime-specific performance and drift",
    "status": "EXPERIMENTAL",
    "implementation": "Prior regime bounds and abstention",
    "next": "Validate decay and controlled reactivation."
  },
  {
    "id": "A05",
    "name": "Microstructure",
    "reuse": "desktop_stream",
    "phase": 4,
    "requirements": "Historical L2 depth and signed prints",
    "status": "BLOCKED",
    "implementation": "Top-of-book microprice and imbalance",
    "next": "Historical tick impact and relative volume unverified."
  },
  {
    "id": "A06",
    "name": "Bayesian probability",
    "reuse": "daily_learning means only",
    "phase": 6,
    "requirements": "Independent outcome counts",
    "status": "EXPERIMENTAL",
    "implementation": "Beta win intervals and Dirichlet class priors",
    "next": "No independent calibration panel."
  },
  {
    "id": "A07",
    "name": "Volatility surface",
    "reuse": "greeks",
    "phase": 5,
    "requirements": "Synchronous multi-expiry prices and rates",
    "status": "BLOCKED",
    "implementation": "Per-strike IV and vertical consistency screens",
    "next": "Fit term structure on synchronized multi-expiry histories."
  },
  {
    "id": "A08",
    "name": "Purged validation and CPCV",
    "reuse": "strategy_validation",
    "phase": 2,
    "requirements": "Event-end purging, embargo and trial correction",
    "status": "TESTED",
    "implementation": "Purging, embargo and combinatorial folds",
    "next": "Fixed-path diagnostics only. Nested selection and PBO remain."
  },
  {
    "id": "A09",
    "name": "Dynamic risk budgeting",
    "reuse": "risk_supervisor",
    "phase": 7,
    "requirements": "Tail loss and drawdown stress history",
    "status": "EXPERIMENTAL",
    "implementation": "Downward-only sizing and tail losses",
    "next": "Validate joint exposure and stress thresholds."
  },
  {
    "id": "A10",
    "name": "Market internals",
    "reuse": "institutional flow UI",
    "phase": 4,
    "requirements": "Dated constituent universes and weights",
    "status": "BLOCKED",
    "implementation": "Point-in-time constituent adapter",
    "next": "Obtain dated membership, volumes, sector and futures panels."
  },
  {
    "id": "A11",
    "name": "Statistical arbitrage",
    "reuse": "No paired study",
    "phase": 8,
    "requirements": "Aligned related instruments",
    "status": "BLOCKED",
    "implementation": "Pair residual and half-life adapter",
    "next": "Acquire aligned pairs and test cointegration stability."
  },
  {
    "id": "A12",
    "name": "Change points",
    "reuse": "research_regime",
    "phase": 4,
    "requirements": "Sequential drift thresholds and delays",
    "status": "EXPERIMENTAL",
    "implementation": "Two-sided CUSUM on daily returns",
    "next": "Validate detection delay. No posterior break probability."
  },
  {
    "id": "A13",
    "name": "Ensemble and stacking",
    "reuse": "research_models",
    "phase": 6,
    "requirements": "Enough independent folds for calibration",
    "status": "EXPERIMENTAL",
    "implementation": "Fixed shrinkage ensemble versus prior",
    "next": "Need independent out-of-fold data for stacking."
  },
  {
    "id": "A14",
    "name": "Uncertainty",
    "reuse": "strategy_validation",
    "phase": 3,
    "requirements": "Chronological residuals and shift monitoring",
    "status": "EXPERIMENTAL",
    "implementation": "Residual quantiles, range checks, abstention",
    "next": "Check coverage and drift on future sessions."
  },
  {
    "id": "A15",
    "name": "Reinforcement learning",
    "reuse": "No offline environment",
    "phase": 8,
    "requirements": "Independent action rewards and execution costs",
    "status": "EXPERIMENTAL",
    "implementation": "Offline contextual skip versus accept",
    "next": "No counterfactual fills. No deep RL training."
  },
  {
    "id": "A16",
    "name": "Genetic optimization",
    "reuse": "Fixed preset research",
    "phase": 8,
    "requirements": "Finite trial budget and sealed sample",
    "status": "EXPERIMENTAL",
    "implementation": "Two-generation constrained score search",
    "next": "Sparse training blocks real optimization. Need nested evaluation."
  },
  {
    "id": "A17",
    "name": "Causal analysis",
    "reuse": "No causal identification",
    "phase": 8,
    "requirements": "Dated event and confounder panel",
    "status": "BLOCKED",
    "implementation": "Exact-stratum event contrasts",
    "next": "No dated confounder panel or identification design."
  },
  {
    "id": "A18",
    "name": "Execution and slippage",
    "reuse": "weekly_v2, paper_desk",
    "phase": 7,
    "requirements": "Realistic spread, depth and latency history",
    "status": "IN_PROGRESS",
    "implementation": "Queued fills and friction shocks",
    "next": "Measure actual latency and calibrate fill probabilities."
  },
  {
    "id": "A19",
    "name": "Autonomous research",
    "reuse": "desk_evidence, daily_learning",
    "phase": 9,
    "requirements": "Dataset provenance and bounded comparisons",
    "status": "IN_PROGRESS",
    "implementation": "Finite batch and local SQLite trial registry",
    "next": "No automatic promotion. Version transition and independent review pending."
  },
  {
    "id": "A20",
    "name": "Adversarial simulation",
    "reuse": "band_stress, desk_replay",
    "phase": 10,
    "requirements": "Combined failure injection and recovery times",
    "status": "IN_PROGRESS",
    "implementation": "Gap, depth, cost, stale and restart scenarios",
    "next": "Extend crash, IV, recovery-time and database fault suite."
  }
];
