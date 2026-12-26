# Nifty opening-range retest audit

The retest lagged in October and November 2026 because it passed on profitable breakouts that moved away without a qualifying return to the range boundary. When both rules traded, the retest improved October net P&L and was nearly flat versus the baseline in November. None of the 14 unresolved retest trades can be filled under the original rules using the saved October and November candles.

## P&L on comparable sessions

Both sides of each comparison have a resolved trade or a rule-based skip. A skip contributes ₹0. An unresolved trade excludes that date from both sides. The runs retain one lot, modeled fees and slippage, and the queued exit with a 25% volume cap.

| Period | Comparable sessions | Baseline net | Retest net | Retest minus baseline | Effect of retest skips | Effect of trades both rules filled |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| October | 9 of 20 | ₹21,960.70 | ₹6,608.82 | −₹15,351.88 | −₹19,805.25 on 4 dates | +₹4,453.37 on 5 dates |
| November | 15 of 19 | ₹41,929.13 | ₹17,352.33 | −₹24,576.80 | −₹24,615.78 on 4 dates | +₹38.98 on 10 dates |
| Combined | 24 of 39 | ₹63,889.83 | ₹23,961.15 | −₹39,928.68 | −₹44,421.03 on 8 dates | +₹4,492.35 on 15 dates |

The four October skips avoided a ₹3,993.40 loss on October 21 and passed on three winners. October 15 and 29 alone contributed ₹19,863.89 to the baseline. On the five dates both strategies filled, the later retest entries collectively cost ₹1,384.50 more at raw prices. Differences in exit prices added ₹5,876.00 and the net difference in fees and slippage was −₹38.13. October 30 drove the improvement. The baseline stopped out for −₹2,593.84 and a later retest hit its target for +₹4,093.31.

The four November skips avoided a ₹3,656.74 loss on November 19 and passed on three winners. On November 6 the baseline bought the 24550 CE at 09:36 IST and netted ₹21,878.41 on its target exit. The retest never confirmed that day. November 6 accounted for about 89% of the month’s paired shortfall. The ten dates where both rules traded had identical modeled exit times and raw exit premiums. Entry prices improved the retest result by ₹39.00 before a ₹0.02 difference in costs.

## Audit of the unresolved fills

The three local archives contain 47 index sessions and option candles for 46 dates across October, November and December 1–10. Each date with an option archive has one contract, selected by the baseline. The option records contain OHLC and reported volume. I found no same-date duplicate contract archive or historical bid/ask data in the saved research files. The local SQLite ledgers store trade, decision or journal records, and the inspected runtime logs did not contain October or November records.

### Six required contracts are absent

All six require the December 29, 2026 expiry. The saved candles cannot supply the requested contract at the required date and time.

| Session | Retest entry time, IST | Required contract | Archived contract |
| --- | --- | --- | --- |
| Oct 5 | 11:00 | 22500 PE | 22600 CE |
| Oct 7 | 11:12 | 22700 CE | 22600 PE |
| Oct 22 | 10:51 | 22700 CE | 22750 CE |
| Oct 23 | 09:48 | 22700 PE | 22650 PE |
| Nov 13 | 09:57 | 25250 CE | 25200 CE |
| Nov 16 | 14:15 | 25200 PE | 25350 CE |

### Seven October entries have a zero-volume candle

The next-open entry model requires at least 65 units in the scheduled candle. The exact contract was archived in each case. Its scheduled entry candle reported zero traded units. Each subsequently had a candle with one lot of traded volume before the 15:20 cutoff. No index stop or target was touched in the completed candles between the scheduled entry and the first later eligible candle.

| Session | Contract | Scheduled entry, IST | First later candle with a lot, IST | Reported units | Delay |
| --- | --- | --- | --- | ---: | ---: |
| Oct 1 | 22600 CE | 10:06 | 10:09 | 390 | 3 min |
| Oct 6 | 22650 CE | 09:54 | 10:27 | 65 | 33 min |
| Oct 8 | 22450 PE | 09:51 | 10:09 | 65 | 18 min |
| Oct 14 | 22650 PE | 13:57 | 14:03 | 65 | 6 min |
| Oct 19 | 22950 PE | 12:09 | 12:21 | 130 | 12 min |
| Oct 26 | 22550 CE | 11:36 | 11:42 | 65 | 6 min |
| Oct 27 | 22750 CE | 11:48 | 11:51 | 65 | 3 min |

Four had qualifying volume within six minutes. These candles could support a separate delayed-entry sensitivity. Full-candle volume cannot verify that an order could have filled at that candle’s open, so there are no replacement fills or P&L values in this audit.

### One November exit is below the volume cap

On November 3, the 23650 CE entry was eligible. The 15:21, 15:24 and 15:27 IST exit candles reported 0, 65 and 0 units. At 25% participation, the exit needed 260 units. At 50%, it still needed 130. A 100% participation sensitivity modeled an exit at the 15:27 close of the 15:24 candle for **+₹3,465.66** net on the retest trade. This scenario assumes capturing all recorded volume in that candle and leaves the 25% result unresolved.

## Conclusion

The saved data support explaining the retest’s lag and testing delayed entries separately. The same data leave full October and November retest P&L unknown at the original rules. Conservatively, the retest stays research-only. The analysis used existing files and did not change the strategy or trade journal.
