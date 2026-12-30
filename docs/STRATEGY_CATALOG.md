# Strategy variants

weekly-v1 remains the primary paper strategy. weekly-v2 is isolated shadow. In the archive baseline, the first opening trend and Bollinger RSI reentry per family use existing strategy_choice rules. Foundation adds the stricter risk checks. Expanded includes weekly_filters channel breakout and EMA pullback. The tight variant changes the 20% premium stop to 10%. Vol applies atr_bps divided by 100 clipped to 0.10–0.20 as a heuristic. These last two tests use 10 bps only.

A trigger precedes option selection. A rejection may cover many strikes. Neither repeated touches nor every later move constitutes another independent trial. Compare net and exposures in [performance](PERFORMANCE_COMPARISON.md).
