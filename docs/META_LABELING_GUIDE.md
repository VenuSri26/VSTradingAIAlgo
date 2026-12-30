# Meta-labels

Use quant_validation.barrier with positive volatility and a finite horizon. Intrabar ambiguity resolves stop first. The forecast uses closed replay exit reasons TARGET, STOP and SESSION_END. Queued exit prices determine realized outcomes. Skips and unresolved labels cannot be treated as negatives. Only earlier completed days with matching strategy and version enter predict. See test_target_stop_timeout.
