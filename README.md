# Momentum

Volume-price momentum for Indian stocks. Sample: Sensex 30 + Quick Heal, 1–15 Dec 2026.

## VP Force (the single metric)

```
RVOL     = today's volume / median volume of previous 50 sessions
VP Force = RVOL x daily price % change        (3-day average shown)
```

- Uncapped, signed (+/-). No ceiling, no floor.
- Price up + volume explosion = big positive. Price down + volume explosion = big negative.
- Median baseline, not mean: a 20-day mean absorbs explosion days and the metric dies while price still rises (Quick Heal, Dec 2026). Median ignores outliers, baseline stays at true normal volume.
- Quick Heal: 3 Dec VP Force 2.4 -> 4 Dec 592 -> 9 Dec 6,263 -> 15 Dec 995. Sensex stocks same days: roughly -2 to +3.5.

## Other metrics on the graph

RVOL (median-based, log scale), MFI, CMF, OBV trend, Price % since 1 Dec, RSI.
Each stock is a coloured line; tap a line for the stock name, tap legend to isolate.

## Files

- `index.html` — graph page (data embedded)
- `metrics.json` — computed metrics, 31 stocks x 11 sessions
- `build.py` — fetch (Yahoo Finance) + compute. Latest session close is null in Yahoo candles; build uses `meta.regularMarketPrice`.

Next: scale to 3–4k stocks from NSE/BSE bhavcopy (brainstorm stage, universe/filter undecided).
