# Fill interpretation

The archive uses modeled bid and ask from candle prices. Depth is approximated by volume. Require one lot within 25% participation and queue exits through available bars. Review stop overruns, latency, unresolved dates and stressed friction together. Simulated microprice and imbalance cannot recover actual queue position. No partial-fill validation or fitted slippage model is claimed. See test_quote_checks and test_trigger_then_disconnect.
