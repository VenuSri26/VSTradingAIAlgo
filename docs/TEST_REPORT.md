# Local verification on 30 December 2026

Baseline 409 backend tests. Final isolated mock run 423 passed with one warning in 24.36 seconds. Two launcher checks passed. pip check clean. Frontend research render and builds passed. A malformed spread manifest initially raised KeyError. After correction the complete suite passed. Local /quant returned 200. The report API served six cases. Health returned PAPER_ONLY and live orders false. The desktop first reported SESSION_REJECTED. At 12:16 IST it recovered with connected, fresh, healthy and ready true, 83 instruments and 41 shadow samples since 12:15:35. The 12:15 screen had no trend or reentry setup. No paired signals were recorded. This point check cannot verify full-session continuity or forward fills.

The 14 new tests cover budget and daily limits, duplicate handling, quote quality, disconnects, recovery, purging, ambiguous barriers, negative EV, calibration abstention, signal vetoes, synthetic panels, bounded research and repeat registration. Run from backend in isolated mock mode with python -m pytest -q tests. Run node test-research.mjs from frontend. Do not point tests at an operational ledger.

No new end-to-end partial-fill test, proof of every safety scenario, pen test, remote CI result, mobile device test or live-market validation. See [limitations](KNOWN_LIMITATIONS.md).
