# V7.9.0-paper-rc1 baseline

GitHub default fb1ee8c matched the clean attached checkout. Isolated branch codex/quant-evidence-v79. Roll back by selecting the original codex/future-v2-strategy release with its own database. Never downgrade a migrated database in place.

Reviewed tracked layout including 226 backend files, 45 frontend files, deployment, scripts and docs, README, deployment instructions, config, dependency pins and migrations. Existing FastAPI/React application includes Kite, mock, streaming and fallback services, rule agents, paper monitoring, diagnostics, alerts and Strategy Lab. Four presets use archived contracts. There is no verified calibrated champion. The original checkout holds private candles separately.

Debt includes multiple market clocks, separate paper and replay cost models, historical deployment instructions, inconsistent version comments in dependencies, and incomplete test isolation. The old lifecycle fixture compares September quotes with wall time. The deployment assumes a Linux environment and shared state. Running multiple embedded schedulers risks duplicate work.
