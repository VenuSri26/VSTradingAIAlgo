# Local research and paper architecture

The existing Windows launcher hosts React and the Python desktop supervisor on loopback. Authenticated market data flows to desktop_stream.Runtime and two independent simulated ledgers. paper_rules ranks completed setups. quant_guard adds lot, loss, day and reward checks before a simulated fill. paper_desk stores screening diagnostics in the additive desk_screen_log table. The operational journal and shadow database retain existing histories. No broker submission path was added.

The offline branch reads NIFTY and expiry Parquet files. quant_archive reuses weekly signals and queued exits. quant_study combines quant_validation, quant_context and quant_lab diagnostics. Private SQLite trials and observations remain separate from operational state. A report is atomically replaced after aggregation. The desktop GET /_desktop/quant serves that fixed file to /quant. GET /_desktop/paper exposes limits and screen information. The research view cannot approve a model.

See [delivery](docs/ADVANCED_QUANT_DELIVERY.md) and [feature storage](docs/FEATURE_STORE_GUIDE.md).
