# Requirement coverage

IDs follow the numbered brief. Paths are relative to backend/app or backend/tests unless qualified. File and test columns identify the nearest subsystem and available evidence. IN_PROGRESS means partial or unverified coverage. For outstanding rows the subsystem is context only and no passing requirement test is implied. Documentation and process entries use manual review.

## 1. Role and objective

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 1.01 | Your mission is to upgrade my existing VSTradingAI project into a robust, evidence-driven, AI-powered quantitative trading platform focused on identifying high-probability NIFTY50 intraday options trading opportunities. | QUANT_REPORT.md / competition.py | test_research_competition.py | IN_PROGRESS |
| 1.02 | The primary objective is to maximize sustainable risk-adjusted profitability, improve trade selection accuracy, reduce unnecessary trades and minimize drawdown. | QUANT_REPORT.md / competition.py | test_research_competition.py | IN_PROGRESS |
| 1.03 | Do not optimize exclusively for win rate. | QUANT_REPORT.md / competition.py | test_research_competition.py | IN_PROGRESS |

## 2. Existing project context

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 2.01 | Python backend | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.02 | FastAPI REST services | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.03 | React frontend | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.04 | Zerodha Kite Connect integration | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.05 | AWS Lightsail Ubuntu deployment | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.06 | Paper trading engine | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.07 | Strategy engine | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.08 | Risk management | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.09 | Telegram alerts or planned integration | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.10 | Autonomous market monitoring | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.11 | BUY CE, BUY PE and NO_TRADE decisions | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.12 | Inspect the actual repository to confirm which features exist. Do not assume that previously planned features have been implemented. | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.13 | Preserve all working functionality. | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |
| 2.14 | Do not unnecessarily rewrite the existing architecture. | PROJECT_AUDIT.md / CURRENT_ARCHITECTURE.md | test_v78_paper_loop_certification.py | IN_PROGRESS |

## 3. Personal project isolation

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 3.01 | This is a personal project, not an employer-owned project. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |
| 3.02 | Work only within the explicitly selected VSTradingAI repository. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |
| 3.03 | Do not access unrelated employer repositories, documents, databases or credentials. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |
| 3.04 | Do not use employer cloud resources or paid services without explicit authorization. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |
| 3.05 | Do not upload personal trading data to external services. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |
| 3.06 | Never commit API keys, access tokens or secrets. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |
| 3.07 | Prefer free and open-source tools. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |
| 3.08 | Do not provision chargeable resources without approval. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |
| 3.09 | Report estimated API, data, infrastructure and AI model costs before introducing them. | SECURITY_AUDIT.md | Manual review | IMPLEMENTED |

## 4. Repository research and evaluation

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 4.01 | Inspect the following repositories and their current documentation, source code, releases, dependencies, licenses, security posture and testing coverage. | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.02 | 1. OpenBull | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.03 | 2. OpenAlgo | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.04 | 3. PyKiteConnect | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.05 | 4. Options Quant Engine | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.06 | 5. Kite Algo Bot | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.07 | 6. Algo Options Platform | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.08 | 7. WSC Options Backtester | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.09 | 8. Backtesting-NSE | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.10 | 9. Index Options Backtester | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.11 | 10. Intraday Backtester | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.12 | 11. VectorBT | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.13 | 12. VectorBT Backtesting Skills | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.14 | 13. MLFinPy | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.15 | 14. LightGBM | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.16 | 15. CatBoost | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.17 | 16. HMMlearn | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.18 | 17. AutoGluon | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.19 | 18. Microsoft Qlib | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.20 | 19. Freqtrade / FreqAI | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.21 | 20. River | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.22 | 21. PyOD | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.23 | 22. Optuna | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.24 | 23. Skfolio | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.25 | 24. SHAP | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.26 | 25. QuantStats | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.27 | 26. QuantLib | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.28 | 27. TradingAgents | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.29 | 28. LangGraph | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.30 | 29. NeuralForecast | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.31 | 30. TimesFM | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.32 | 31. Chronos Forecasting | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.33 | Verify that every repository exists and that its documented capabilities match the proposed use case. | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.34 | If a repository is unavailable, unsuitable, abandoned, insecure or license-incompatible, identify a suitable alternative and document the reason. | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.35 | Do not blindly clone, install or merge all repositories. | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.36 | Direct dependency | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.37 | API integration | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.38 | Reusable component | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.39 | Architectural reference | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.40 | Research experiment | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.41 | Not recommended | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.42 | Repository name | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.43 | Verified capabilities | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.44 | Project relevance | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.45 | License | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.46 | Maintenance status | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.47 | Security concerns | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.48 | Dependencies | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.49 | Resource requirements | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.50 | Integration complexity | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.51 | Existing feature overlap | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.52 | Expected technical benefit | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.53 | Recommended integration approach | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |
| 4.54 | Implementation priority | REPOSITORY_EVALUATION.md | Manual review | IN_PROGRESS |

## 5. Phase 0 — Existing project audit

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 5.01 | 1. Inspect the complete repository structure. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.02 | 2. Read README, configuration files and existing architecture documents. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.03 | 3. Inspect Git status and recent commits. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.04 | 4. Identify current application version. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.05 | 5. Identify completed, partial and missing features. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.06 | 6. Identify technical debt. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.07 | 7. Identify security vulnerabilities. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IN_PROGRESS |
| 5.08 | 8. Identify duplicate implementations. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.09 | 9. Identify hardcoded credentials. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IN_PROGRESS |
| 5.10 | 10. Inspect existing database schemas. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.11 | 11. Execute existing tests. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.12 | 12. Record baseline performance and resource consumption. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IN_PROGRESS |
| 5.13 | 13. Identify current deployment limitations. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.14 | 14. Create an isolated development branch. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.15 | 15. Establish a rollback mechanism. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.16 | Do not overwrite uncommitted user changes. | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.17 | PROJECT_AUDIT.md | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.18 | CURRENT_ARCHITECTURE.md | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.19 | REPOSITORY_EVALUATION.md | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.20 | GAP_ANALYSIS.md | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.21 | IMPLEMENTATION_ROADMAP.md | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.22 | BASELINE_TEST_REPORT.md | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |
| 5.23 | SECURITY_AUDIT.md | PROJECT_AUDIT.md / BASELINE_TEST_REPORT.md | BASELINE_TEST_REPORT.md | IMPLEMENTED |

## 6. Market data intelligence engine

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 6.01 | NIFTY50 spot price | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.02 | NIFTY futures | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.03 | India VIX | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.04 | BANK NIFTY | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.05 | Relevant market breadth | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.06 | Option chain snapshots | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.07 | Open interest | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.08 | Change in open interest | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.09 | Option volume | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.10 | Bid and ask prices | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.11 | Available market depth | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.12 | Implied volatility | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.13 | Delta | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.14 | Gamma | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.15 | Theta | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.16 | Vega | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.17 | Historical candles | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.18 | Contract expiry information | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.19 | Instrument master data | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.20 | 1 minute | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.21 | 3 minutes | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.22 | 5 minutes | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.23 | 15 minutes | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.24 | 30 minutes | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.25 | 60 minutes | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.26 | WebSocket streaming where supported | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.27 | REST polling fallback | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.28 | Data validation | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.29 | Duplicate removal | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.30 | Missing data detection | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.31 | Stale data detection | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.32 | Market session awareness | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.33 | Automatic reconnection | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.34 | Rate-limit management | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.35 | Timestamp synchronization | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.36 | Data quality scoring | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.37 | Do not fabricate unavailable market data. | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.38 | Do not claim access to institutional order flow, dealer positions or full order-book data unless the data source actually provides it. | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |
| 6.39 | Use only authorized data sources and respect exchange and broker terms. | live_intelligence.py / data_sources/zerodha_client.py | test_quant_safety.py / test_paper_auto_trader_v78.py | IN_PROGRESS |

## 7. Historical data and research storage

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 7.01 | Evaluate DuckDB and Parquet for historical analytical workloads. | research_archive.py | test_research_competition.py | IN_PROGRESS |
| 7.02 | Historical NIFTY options data ingestion | research_archive.py | test_research_competition.py | TESTED |
| 7.03 | Expired option contract support | research_archive.py | test_research_competition.py | TESTED |
| 7.04 | Historical option chain reconstruction where data permits | research_archive.py | test_research_competition.py | TESTED |
| 7.05 | Point-in-time instrument mapping | research_archive.py | test_research_competition.py | TESTED |
| 7.06 | Historical expiry and lot-size handling | research_archive.py | test_research_competition.py | TESTED |
| 7.07 | Data quality reports | research_archive.py | test_research_competition.py | TESTED |
| 7.08 | Incremental data ingestion | research_archive.py | test_research_competition.py | TESTED |
| 7.09 | Efficient analytical queries | research_archive.py | test_research_competition.py | IN_PROGRESS |
| 7.10 | Use SQLite or PostgreSQL for transactional data according to the existing architecture. | research_archive.py | test_research_competition.py | IN_PROGRESS |
| 7.11 | If historical options data is unavailable, explicitly report the limitation. | research_archive.py | test_research_competition.py | TESTED |
| 7.12 | Never substitute underlying index prices for actual option premiums when reporting options strategy profitability. | research_archive.py | test_research_competition.py | TESTED |
| 7.13 | Synthetic data may be used only for software testing and must be clearly labeled. | research_archive.py | test_research_competition.py | IN_PROGRESS |

## 8. Advanced market analysis engine

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 8.01 | Technical analysis | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.02 | EMA | research_regime.py / opening_range.py | test_research_competition.py | TESTED |
| 8.03 | SMA | research_regime.py / opening_range.py | test_research_competition.py | TESTED |
| 8.04 | RSI | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.05 | MACD | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.06 | ADX | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.07 | ATR | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.08 | VWAP | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.09 | Supertrend | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.10 | Bollinger Bands | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.11 | Opening Range Breakout | research_regime.py / opening_range.py | test_research_competition.py | TESTED |
| 8.12 | Support and resistance | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.13 | Volume analysis | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.14 | Price action | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.15 | Multi-timeframe confirmation | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.16 | Options analysis | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.17 | Put-call ratio | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.18 | Open interest buildup | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.19 | Open interest unwinding | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.20 | Option premium momentum | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.21 | IV percentile where sufficient history exists | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.22 | IV skew | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.23 | Volatility surface | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.24 | Delta-based strike selection | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.25 | Theta decay | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.26 | Gamma sensitivity | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.27 | Bid-ask spread | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.28 | Liquidity scoring | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.29 | Estimated gamma exposure scenarios | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.30 | Clearly distinguish directly observed market data from model-derived estimates. | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.31 | Market structure analysis | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.32 | Break of structure | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.33 | Change of character | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.34 | Liquidity sweep hypotheses | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.35 | Supply and demand zones | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.36 | Breakout confirmation | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.37 | False breakout detection | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.38 | Momentum exhaustion | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.39 | Volume-price divergence | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 8.40 | Treat these patterns as testable hypotheses rather than guaranteed trading signals. | research_regime.py / opening_range.py | test_research_competition.py | IN_PROGRESS |

## 9. Market regime detection

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 9.01 | Use HMMlearn and benchmark it against simpler rule-based approaches. | research_regime.py | Pending | NOT_STARTED |
| 9.02 | Strong bullish trend | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.03 | Weak bullish trend | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.04 | Strong bearish trend | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.05 | Weak bearish trend | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.06 | Sideways market | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.07 | High volatility | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.08 | Low volatility | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.09 | Uncertain market | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.10 | Each strategy must declare its supported market regimes. | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.11 | Reject strategies that are unsuitable for the detected regime. | research_regime.py | test_research_competition.py | IN_PROGRESS |
| 9.12 | Validate regime detection without using future observations. | research_regime.py | test_research_competition.py | IN_PROGRESS |

## 10. Financial machine learning engine

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 10.01 | Use MLFinPy, LightGBM, CatBoost and appropriate existing libraries. | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.02 | Financial feature engineering | research_models.py | test_research_competition.py | TESTED |
| 10.03 | Triple-barrier labeling | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.04 | Meta-labeling | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.05 | Sample weighting | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.06 | Feature selection | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.07 | Class imbalance handling | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.08 | Probability calibration | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.09 | Chronological training and testing | research_models.py | test_research_competition.py | TESTED |
| 10.10 | Model versioning | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.11 | Feature importance | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.12 | Prediction confidence | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.13 | Model performance monitoring | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.14 | Probability of CE target being reached before stop-loss | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.15 | Probability of PE target being reached before stop-loss | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.16 | Probability of no meaningful trading opportunity | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.17 | Expected favorable excursion | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.18 | Expected adverse excursion | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.19 | Logistic Regression | research_models.py | test_research_competition.py | TESTED |
| 10.20 | Random Forest | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.21 | LightGBM | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.22 | CatBoost | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.23 | Gradient boosting | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.24 | AutoGluon ensembles | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.25 | Use simple models as mandatory baselines. | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.26 | Do not assume complex AI models outperform simple models. | research_models.py | test_research_competition.py | IN_PROGRESS |
| 10.27 | Select models only through independently validated results. | research_models.py | test_research_competition.py | IN_PROGRESS |

## 11. Adaptive learning and model monitoring

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 11.01 | Use suitable concepts from FreqAI, River and PyOD. | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.02 | Data drift detection | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.03 | Concept drift detection | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.04 | Feature distribution monitoring | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.05 | Prediction degradation monitoring | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.06 | Anomaly detection | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.07 | Scheduled retraining | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.08 | Model rollback | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.09 | Model registry | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.10 | Champion and Challenger models | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.11 | New models must not automatically replace approved models. | GAP_ANALYSIS.md | Pending | NOT_STARTED |
| 11.12 | Every new model must pass validation and paper trading gates before promotion. | GAP_ANALYSIS.md | Pending | NOT_STARTED |

## 12. Multi-agent intelligence engine

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 12.01 | Evaluate TradingAgents and LangGraph. | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.02 | 1. Market Regime Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.03 | 2. Technical Analysis Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.04 | 3. Price Action Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.05 | 4. Options Chain Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.06 | 5. Volatility Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.07 | 6. Liquidity Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.08 | 7. Gamma Analytics Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.09 | 8. CE Opportunity Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.10 | 9. PE Opportunity Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.11 | 10. News and Economic Event Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.12 | 11. ML Prediction Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.13 | 12. Strategy Selection Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.14 | 13. Risk Management Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.15 | 14. Contrarian Analysis Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.16 | 15. Final Decision Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.17 | 16. Trade Review Agent | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 12.18 | Agent name | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.19 | Timestamp | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.20 | Input data freshness | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.21 | Market observation | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.22 | Directional assessment | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.23 | Confidence | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.24 | Supporting evidence | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.25 | Contradictory evidence | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.26 | Risk factors | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.27 | Recommendation | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.28 | Reasoning summary | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.29 | Use deterministic Python calculations for numerical analysis. | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.30 | Use LLMs primarily for interpretation, summarization, structured reasoning and research. | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.31 | LLMs must never bypass deterministic risk controls or directly place orders. | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |
| 12.32 | Avoid redundant LLM calls and unnecessary API costs. | CURRENT_ARCHITECTURE.md | Manual review | IN_PROGRESS |

## 13. Strategy Discovery and Competition Engine

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 13.01 | Build an independent strategy competition framework. | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.02 | S01: Opening Range Breakout | competition.py / opening_range.py | test_research_competition.py | TESTED |
| 13.03 | S02: VWAP Momentum | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.04 | S03: EMA Trend Following | risk_replay.py / RISK_REPLAY.md | test_risk_replay.py | TESTED |
| 13.05 | S04: Supertrend and ADX | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.06 | S05: Open Interest Breakout | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.07 | S06: Option Premium Breakout | risk_replay.py / RISK_REPLAY.md | test_risk_replay.py | IN_PROGRESS |
| 13.08 | S07: Multi-Timeframe Momentum | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.09 | S08: Volatility Breakout | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.10 | S09: Liquidity Sweep | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.11 | S10: Gamma Exposure-Based Strategy | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.12 | S11: Market Regime Adaptive Strategy | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.13 | S12: ML Directional Prediction | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.14 | S13: ML Meta-Labeling | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.15 | S14: Multi-Model Ensemble | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.16 | S15: Multi-Agent Consensus | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.17 | S16: Relative Strength Strategy | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.18 | S17: Volume Breakout | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.19 | S18: Pullback Continuation | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.20 | S19: False Breakout Reversal | risk_replay.py / RISK_REPLAY.md | test_risk_replay.py | TESTED |
| 13.21 | S20: Hybrid Quantitative Strategy | competition.py / opening_range.py | Pending | NOT_STARTED |
| 13.22 | Each strategy must implement a common interface. | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.23 | Historical periods | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.24 | Capital assumptions | risk_replay.py / RISK_REPLAY.md | test_risk_replay.py | IN_PROGRESS |
| 13.25 | Market data | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.26 | Transaction costs | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.27 | Execution assumptions | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.28 | Position limits | risk_replay.py / RISK_REPLAY.md | test_risk_replay.py | IN_PROGRESS |
| 13.29 | Risk constraints | risk_replay.py / RISK_REPLAY.md | test_risk_replay.py | IN_PROGRESS |
| 13.30 | Implement a Champion-Challenger system. | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.31 | The Champion is the strategy with the strongest independently validated risk-adjusted performance. | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.32 | Challengers continue running in isolated paper trading mode. | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |
| 13.33 | Never select a strategy solely because it has the highest historical win rate. | competition.py / opening_range.py | test_research_competition.py | IN_PROGRESS |

## 14. Strategy optimization engine

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 14.01 | Use Optuna and appropriate financial validation methods. | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.02 | Indicator parameters | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.03 | Entry thresholds | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.04 | Exit thresholds | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.05 | ATR multipliers | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.06 | Stop-loss parameters | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.07 | Target parameters | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.08 | Trading windows | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.09 | Strike selection | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.10 | Confidence thresholds | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.11 | Liquidity thresholds | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.12 | Volatility filters | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.13 | Net profitability | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.14 | Maximum drawdown | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.15 | Profit factor | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.16 | Sharpe ratio | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.17 | Strategy stability | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.18 | Trade frequency | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.19 | Transaction cost sensitivity | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.20 | Nested validation where appropriate | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.21 | Purged cross-validation | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.22 | Embargo periods | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.23 | Walk-forward testing | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.24 | Untouched final holdout data | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.25 | Parameter stability testing | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.26 | Multiple-testing awareness | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |
| 14.27 | Never tune parameters against the final holdout dataset. | IMPLEMENTATION_ROADMAP.md | Pending | NOT_STARTED |

## 15. Realistic backtesting engine

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 15.01 | Evaluate the recommended backtesting repositories and integrate the most suitable components. | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.02 | Actual historical option premiums | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | TESTED |
| 15.03 | Historical contract expiry | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | TESTED |
| 15.04 | Historical lot sizes | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | TESTED |
| 15.05 | Brokerage | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.06 | STT | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.07 | Exchange charges | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.08 | GST | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.09 | SEBI charges | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.10 | Stamp duty | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.11 | Bid-ask spread | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.12 | Slippage | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.13 | Execution latency | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.14 | Partial fills where data supports simulation | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.15 | Rejected orders | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.16 | Liquidity constraints | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | TESTED |
| 15.17 | Gap risk | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.18 | Expiry-day behavior | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.19 | Event-driven backtesting | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.20 | Walk-forward analysis | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.21 | Out-of-sample testing | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.22 | Monte Carlo stress testing | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | TESTED |
| 15.23 | Transaction cost sensitivity testing | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | TESTED |
| 15.24 | Parameter sensitivity testing | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.25 | Market regime analysis | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.26 | Strategy degradation testing | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.27 | Lookahead bias detection | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.28 | Data leakage detection | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.29 | Clearly document limitations of candle-based execution simulation. | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |
| 15.30 | If stop-loss and target are both touched within the same candle and event ordering is unknown, use a conservative execution assumption or higher-resolution data. | option_opening_range.py / competition.py | test_option_opening_range.py / test_research_competition.py | IN_PROGRESS |

## 16. Strategy performance evaluation

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 16.01 | Total trades | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.02 | Winning trades | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.03 | Losing trades | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.04 | Win rate | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.05 | Gross profit | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.06 | Gross loss | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.07 | Net profit after costs | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.08 | Profit factor | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.09 | Average winning trade | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.10 | Average losing trade | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.11 | Expectancy per trade | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.12 | Realized risk-reward ratio | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.13 | Maximum drawdown | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.14 | Sharpe ratio | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.15 | Sortino ratio | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.16 | Recovery factor | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.17 | Maximum consecutive losses | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.18 | Monthly profitability | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.19 | Market regime performance | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.20 | CE performance | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.21 | PE performance | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.22 | Cost sensitivity | competition.py / QUANT_REPORT.md | test_research_competition.py | TESTED |
| 16.23 | Out-of-sample performance | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.24 | Paper trading performance | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.25 | Include confidence intervals and sample sizes wherever meaningful. | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.26 | Win rate: 55–65% | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.27 | Profit factor: above 1.5 | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.28 | Planned risk-reward ratio: minimum 1:2 | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.29 | Maximum drawdown: below 10% | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.30 | Sharpe ratio: above 1.5 | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.31 | Out-of-sample trades: preferably at least 300 | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.32 | Historical period: preferably 2–3 years | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.33 | Paper trading: at least 60 market sessions | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.34 | These are research targets, not guaranteed outcomes. | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.35 | Do not manipulate data, thresholds or reports to achieve these targets. | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |
| 16.36 | If no strategy qualifies, report NO QUALIFIED STRATEGY. | competition.py / QUANT_REPORT.md | test_research_competition.py | IN_PROGRESS |

## 17. Mandatory risk management

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 17.01 | NIFTY50 options only | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.02 | CE and PE buying only | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.03 | No naked option selling | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.04 | Intraday trading only | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.05 | Weekly expiry where available and appropriate | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.06 | Maximum three trades per day | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | TESTED |
| 17.07 | Maximum risk per trade: configurable within 1–2% | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | TESTED |
| 17.08 | Maximum daily loss: 3% | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | TESTED |
| 17.09 | Minimum planned risk-reward ratio: 1:2 | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | TESTED |
| 17.10 | No averaging down | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.11 | No martingale | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.12 | No revenge trading | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.13 | No uncontrolled leverage | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.14 | No trading on stale data | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.15 | No trading on invalid prices | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.16 | No trading when liquidity is insufficient | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.17 | No trading when risk validation fails | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.18 | No duplicate orders | config.py / risk_supervisor.py / store.py | test_risk_supervisor.py concurrent approvals, paper only | IN_PROGRESS |
| 17.19 | No unauthorized strategy activation | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.20 | No automatic live model promotion | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.21 | Capital protection engine | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.22 | Daily loss circuit breaker | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.23 | Emergency kill switch | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.24 | Consecutive loss protection | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.25 | Position reconciliation | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.26 | Order idempotency | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.27 | Maximum position limits | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.28 | Broker connectivity checks | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.29 | Data freshness checks | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.30 | Configurable expiry-day restrictions | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.31 | Default to NO_TRADE whenever uncertainty, data quality or risk conditions prevent reliable validation. | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | IN_PROGRESS |
| 17.32 | Live trading must remain disabled throughout this development and validation project. | config.py / risk_supervisor.py / store.py | test_quant_safety.py / test_risk_supervisor.py | TESTED |

## 18. Final trading decision engine

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 18.01 | Decision ID | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.02 | Timestamp | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.03 | Market regime | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.04 | Selected strategy | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.05 | Model version | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.06 | BUY_CE, BUY_PE or NO_TRADE | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.07 | Candidate strike | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.08 | Expiry | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.09 | Entry reference price | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.10 | Stop-loss | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.11 | Target | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.12 | Planned risk-reward ratio | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.13 | Calibrated target probability | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.14 | Expected value after estimated costs | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.15 | Position size | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.16 | Data quality | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.17 | Agent consensus | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.18 | Risk validation | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.19 | Supporting evidence | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.20 | Contradictory evidence | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.21 | Rejection reasons | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.22 | Distinguish calibrated statistical probabilities from heuristic confidence scores. | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |
| 18.23 | A high confidence score alone must never authorize a trade. | paper_auto_trader.py | test_paper_auto_trader_v78.py | IN_PROGRESS |

## 19. Dashboard enhancements

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 19.01 | Extend the existing React dashboard rather than replacing it. | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.02 | 1. Executive Trading Dashboard | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.03 | 2. Live Market Intelligence | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.04 | 3. NIFTY Option Chain | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.05 | 4. Options Greeks and IV | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.06 | 5. Market Regime Analysis | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.07 | 6. CE vs PE Opportunity Analysis | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.08 | 7. Multi-Agent Analysis | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.09 | 8. Strategy Leaderboard | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | TESTED |
| 19.10 | 9. Champion vs Challenger | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.11 | 10. Historical Backtesting | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.12 | 11. Walk-Forward Analysis | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.13 | 12. ML Model Leaderboard | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | TESTED |
| 19.14 | 13. Prediction Accuracy | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.15 | 14. Risk Management | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.16 | 15. Paper Trading | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.17 | 16. Trade Journal | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.18 | 17. Explainable AI | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.19 | 18. Data Quality Monitor | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | TESTED |
| 19.20 | 19. Model Drift Monitor | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.21 | 20. System Health | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.22 | 21. Configuration and Settings | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.23 | Responsive mobile-friendly layouts | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.24 | Clear tables | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | TESTED |
| 19.25 | Interactive charts | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.26 | Date filters | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.27 | Strategy filters | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.28 | CSV exports | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.29 | JSON exports | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.30 | Performance reports | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.31 | Error and warning indicators | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.32 | Every performance chart must distinguish backtested, paper and live results. | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |
| 19.33 | Do not display simulated results as actual trading profits. | frontend/src/components/ResearchComparison.tsx | frontend/test-research.mjs | IN_PROGRESS |

## 20. Telegram integration

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 20.01 | Market opening status | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.02 | System health | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.03 | High-quality paper trading signals | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.04 | Paper trade entry | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.05 | Paper trade exit | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.06 | Stop-loss | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.07 | Target achieved | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.08 | Risk rejection | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.09 | Daily loss limit | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.10 | Broker disconnection | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.11 | Stale market data | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.12 | Model drift | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.13 | Daily performance summary | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.14 | Weekly strategy performance | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.15 | Champion-Challenger comparison | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |
| 20.16 | Implement rate limiting and duplicate notification prevention. | CURRENT_ARCHITECTURE.md | Pending | NOT_STARTED |

## 21. Testing and quality assurance

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 21.01 | Unit testing | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.02 | Integration testing | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.03 | API testing | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.04 | Database testing | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | TESTED |
| 21.05 | Historical data ingestion | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | TESTED |
| 21.06 | Backtesting accuracy | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.07 | Strategy calculations | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.08 | Financial ML pipelines | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.09 | Data leakage prevention | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | TESTED |
| 21.10 | Risk management | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | TESTED |
| 21.11 | Order lifecycle | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.12 | Paper trading | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | TESTED |
| 21.13 | Broker failure simulation | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.14 | WebSocket recovery | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.15 | Dashboard functionality | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.16 | Security | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.17 | Regression testing | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | TESTED |
| 21.18 | Resource consumption | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.19 | Use mocked broker services for automated tests. | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.20 | Tests must never submit real broker orders. | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.21 | Verify that live order placement is disabled at multiple independent layers. | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |
| 21.22 | Do not mark a test as passed unless it has actually executed successfully. | PROJECT_STATUS.md | backend/tests / frontend/test-research.mjs | IN_PROGRESS |

## 22. Deployment and infrastructure

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 22.01 | Preserve compatibility with the existing AWS Lightsail Ubuntu environment. | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.02 | Evaluate resource requirements before introducing heavy dependencies. | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.03 | Lightweight CPU-based models | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.04 | Local model training where practical | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.05 | DuckDB | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.06 | Parquet | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.07 | Efficient caching | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.08 | Background workers | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.09 | Configurable services | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.10 | Minimal unnecessary dependencies | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.11 | Heavy ML frameworks and forecasting models should be optional research components. | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.12 | Do not install all AI libraries into the production runtime. | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.13 | Core trading | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.14 | Research | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.15 | Machine learning | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.16 | AI agents | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.17 | Testing | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.18 | Development | QUANT_REPORT.md | Manual review | IN_PROGRESS |
| 22.19 | Do not deploy to production or provision new infrastructure without explicit approval. | QUANT_REPORT.md | Manual review | IN_PROGRESS |

## 23. Implementation roadmap

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 23.01 | Organize development into independently testable milestones. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.02 | Phase 0 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.03 | Project audit, repository evaluation and baseline testing. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.04 | Phase 1 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.05 | Market data reliability and historical options data. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.06 | Phase 2 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.07 | Realistic options backtesting and research storage. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.08 | Phase 3 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.09 | Advanced market analysis and options intelligence. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.10 | Phase 4 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.11 | Market regime detection and baseline strategies. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.12 | Phase 5 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.13 | Financial machine learning and meta-labeling. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.14 | Phase 6 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.15 | Strategy discovery and competition. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.16 | Phase 7 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.17 | Optimization and independent validation. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.18 | Phase 8 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.19 | Multi-agent intelligence and explainable decisions. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.20 | Phase 9 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.21 | Dashboard, reporting and Telegram enhancements. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.22 | Phase 10 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.23 | Security, regression testing and deployment readiness. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.24 | Phase 11 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.25 | Extended paper trading and Champion-Challenger evaluation. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.26 | Phase 12 | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.27 | Final readiness assessment. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.28 | Use the existing project versioning scheme after identifying its current version. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |
| 23.29 | Do not arbitrarily reset or inflate version numbers. | IMPLEMENTATION_ROADMAP.md | Manual review | IMPLEMENTED |

## 24. Autonomous development instructions

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 24.01 | Execute development in controlled batches. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.02 | 1. Identify the current milestone. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.03 | 2. Inspect relevant existing code. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.04 | 3. Select the smallest useful implementation. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.05 | 4. Implement working functionality. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.06 | 5. Add automated tests. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.07 | 6. Execute tests. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.08 | 7. Fix discovered issues. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.09 | 8. Run regression checks. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.10 | 9. Update documentation. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.11 | 10. Record actual changes. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.12 | 11. Create a meaningful Git commit when appropriate. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.13 | 12. Proceed to the next milestone if safe. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.14 | Do not stop after producing a plan when implementation is possible. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.15 | Do not repeatedly create architecture documents instead of implementing functionality. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.16 | Do not create empty modules, placeholder implementations or mock features and mark them as completed. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.17 | If blocked by credentials, missing historical data, permissions, licensing, infrastructure limitations or paid services, document the blocker and continue with independent tasks. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 24.18 | Stop and request approval before destructive changes, external data transfers, chargeable operations, production deployments or live trading. | PROJECT_STATUS.md | Manual review | IN_PROGRESS |

## 25. Progress tracking

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 25.01 | Current phase | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.02 | Overall completion percentage based on acceptance criteria | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.03 | Completed functionality | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.04 | Partially completed functionality | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.05 | Pending functionality | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.06 | Files created | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.07 | Files modified | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.08 | Repositories evaluated | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.09 | Components integrated | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.10 | Tests executed | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.11 | Tests passed | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.12 | Tests failed | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.13 | Known defects | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.14 | Blockers | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.15 | Estimated remaining effort | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.16 | Next actionable task | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.17 | Maintain a REQUIREMENTS_TRACEABILITY_MATRIX.md mapping every requirement to its implementation files, tests and verification status. | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.18 | NOT_STARTED | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.19 | IN_PROGRESS | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.20 | IMPLEMENTED | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.21 | TESTED | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.22 | VERIFIED | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.23 | BLOCKED | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.24 | DEFERRED | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |
| 25.25 | Never report 100% completion while mandatory requirements remain unverified. | PROJECT_STATUS.md / this matrix | Manual review | IMPLEMENTED |

## 26. Definition of done

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 26.01 | Existing working functionality is preserved. | PROJECT_STATUS.md | PROJECT_STATUS.md | IN_PROGRESS |
| 26.02 | Recommended repositories have been evaluated. | PROJECT_STATUS.md | PROJECT_STATUS.md | IN_PROGRESS |
| 26.03 | Selected components are integrated and tested. | PROJECT_STATUS.md | PROJECT_STATUS.md | IN_PROGRESS |
| 26.04 | Historical options data limitations are documented. | PROJECT_STATUS.md | PROJECT_STATUS.md | VERIFIED |
| 26.05 | Backtesting includes realistic costs and execution assumptions. | PROJECT_STATUS.md | PROJECT_STATUS.md | IN_PROGRESS |
| 26.06 | Multiple strategies have been evaluated fairly. | PROJECT_STATUS.md | PROJECT_STATUS.md | IN_PROGRESS |
| 26.07 | Financial ML models have independent validation. | PROJECT_STATUS.md | Pending | BLOCKED |
| 26.08 | Risk controls cannot be bypassed by AI agents. | PROJECT_STATUS.md | PROJECT_STATUS.md | IN_PROGRESS |
| 26.09 | Champion-Challenger evaluation is operational. | PROJECT_STATUS.md | Pending | NOT_STARTED |
| 26.10 | Paper trading is operational. | PROJECT_STATUS.md | PROJECT_STATUS.md | TESTED |
| 26.11 | Dashboard and reports display actual verified results. | PROJECT_STATUS.md | PROJECT_STATUS.md | TESTED |
| 26.12 | Regression tests pass. | PROJECT_STATUS.md | PROJECT_STATUS.md | VERIFIED |
| 26.13 | Security checks are completed. | PROJECT_STATUS.md | PROJECT_STATUS.md | IN_PROGRESS |
| 26.14 | Deployment and rollback instructions are documented. | PROJECT_STATUS.md | PROJECT_STATUS.md | VERIFIED |
| 26.15 | Live trading remains disabled. | PROJECT_STATUS.md | PROJECT_STATUS.md | VERIFIED |
| 26.16 | Remaining external dependencies and paper trading requirements are explicitly reported. | PROJECT_STATUS.md | PROJECT_STATUS.md | VERIFIED |

## 27. Final deliverables

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 27.01 | Working source code | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.02 | Automated test suite | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.03 | Updated README | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.04 | Architecture documentation | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.05 | Repository evaluation matrix | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.06 | Strategy leaderboard | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.07 | ML model leaderboard | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.08 | Backtesting reports | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.09 | Risk management report | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.10 | Security audit | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.11 | Performance benchmark | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.12 | Deployment guide | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.13 | Rollback guide | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.14 | User guide | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.15 | Final implementation report | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.16 | Remaining gaps and blockers | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 27.17 | Recommended next actions | QUANT_REPORT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |

## 28. Start execution

| ID | Requirement | Implementation or context | Tests or evidence | Status |
|---|---|---|---|---|
| 28.01 | Start with Phase 0 immediately. | PROJECT_AUDIT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 28.02 | Inspect the existing VSTradingAI repository, establish the baseline and evaluate the recommended GitHub repositories. | PROJECT_AUDIT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 28.03 | Then proceed with actual implementation in the correct dependency order. | PROJECT_AUDIT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 28.04 | Prioritize a small number of high-value, verified integrations over unnecessary complexity. | PROJECT_AUDIT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 28.05 | Your ultimate goal is not to create the largest trading application. | PROJECT_AUDIT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |
| 28.06 | Your goal is to create a reliable, explainable, measurable and risk-controlled quantitative trading system that can demonstrate whether it has a genuine trading edge. | PROJECT_AUDIT.md / PROJECT_STATUS.md | Manual review | IN_PROGRESS |

## Weekly backtest extension

| Requirement | Implementation | Verification | Status |
|---|---|---|---|
| Weekly front expiry, lower premiums, fixed 5% debit limit on INR 10,000 and 100,000 | weekly_replay.py / risk_replay.py / WEEKLY_REPLAY.md | test_weekly_replay.py and both local reports | TESTED |
| Channel breakout, EMA pullback, band reentry, cost and volume vetoes and paired controls | weekly_filters.py / weekly_replay.py / risk_replay.py / FILTER_STUDY.md | test_weekly_filters.py and six local reports | TESTED |
| Previously unseen weekly band reentry, regime, RSI, volatility and combined | band_holdout.py / BAND_HOLDOUT.md | test_band_holdout.py and two reproducible JSON reports | TESTED |
| Additional RSI sample, expiry clusters, regimes and fixed-fill cost sensitivity | band_holdout.py / band_stress.py / RSI_EXTENSION.md | test_band_holdout.py and two report renders | TESTED |
