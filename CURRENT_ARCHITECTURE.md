# Current architecture

React services call FastAPI routes. The data source, market_data_service, kite_ticker_runtime and live_intelligence feed pipeline and paper_auto_trader. The bridge builds draft setups. The orchestrator, risk_supervisor and store handle approved paper activity. Monitor and trade management record exits. The decision audit log and SQLite ledger feed journal and reports. Notification workers run under the app lifespan.

SQLite migrations 001–010 cover sessions, positions, setups, paper trades, events, risk state, intelligence, trade management, automation, entry evidence and separate backtest rows. Strategy Lab uses strategy_validation and opening_range. option_opening_range replays one archived contract per date. Brokers are outside the research path. See DEPLOYMENT_7.9.0.md for Linux service layout.

Offline path: research_archive validates saved JSON and indexes individual observations in a separate SQLite file. competition sends the validated in-memory sessions through option_opening_range, research_regime and research_models. ResearchComparison reads the resulting local file directly in the browser. No ledger, notification or execution interface consumes these scores.
