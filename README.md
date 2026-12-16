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

- `index.html` — main page: all-NSE VP Force AUC ranking, click stock for popup with 5-day price/volume/VP graphs (mobile-first, near-fullscreen sheet on phones); sortable columns, honest showing-X-of-Y counts with show-more, sticky search/filters/header
- `sensex.html` — Sensex 30 + Quick Heal metric graph
- `all.html` — redirect stub to index
- `metrics.json` — computed metrics, 31 stocks x 11 sessions
- `build.py` — fetch (Yahoo Finance) + compute. Latest session close is null in Yahoo candles; build uses `meta.regularMarketPrice`.

Next: scale to 3–4k stocks from NSE/BSE bhavcopy (brainstorm stage, universe/filter undecided).

## All stocks ranking (`index.html`)

All NSE EQ stocks (2,514 qualifying, 15 Dec 2026), last 7 sessions (7–15 Dec 2026):

- Daily VP Force as above (50-session median volume baseline).
- **AUC** = trapezoidal area under daily VP Force curve over 7 sessions, dx=1: `Σ (VP_i + VP_{i+1})/2`. Ranked descending.
- Tap a stock: popup (close button / backdrop / Esc) with last-5-day price, volume (single unit per chart) and VP Force (symlog scale) graphs. Ranking window is 7 sessions; popup graphs are the last 5, labelled as such.
- Quick Heal ranks **#1, AUC 21,185**. Reliance #2,200, AUC -6.2.
- Data: NSE bhavcopy (`sec_bhavdata_full`), cached locally in `bhavcopy/` (not pushed). Holiday files duplicate previous session — deduped by hash in `build_all.py`.
- `build_all.py` regenerates `all-data.json`; data is embedded in `index.html` for portability.

## Price–Volume Correlation (`r.html`)

All NSE EQ stocks traded all last 7 sessions (8–16 Dec 2026, 2,750 stocks): Pearson r between raw closing price and raw volume, sorted descending. Each card: name, r, one graph with price line + volume bars (own scales), actual price/volume values. `build_r.py` regenerates `r-data.json` + `r.html` from cached bhavcopy.

Update 16 Dec night: `r.html` now sorts by co-trend score = min(corr(price,time), corr(volume,time)) over 7 sessions — high only when both price and volume rise; plain price-volume r dropped (it also rewards both-falling). Top: HLEGLAS 0.867; QUICKHEAL -0.575 (volume trend down after 9 Dec peak).
Liquidity filter: average daily turnover (price x volume, 7d) chips All / >=Rs1cr / >=Rs5cr / >=Rs10cr, default >=Rs1cr/day + price >=Rs20 (1,576 stocks).
Cards show full company name (NSE EQUITY_L.csv) + symbol; clicking opens Google Finance quote SYMBOL:NSE. Search matches name or symbol.
Score now best window: max over last 3-7 sessions of min(corr(price,time),corr(volume,time)), window shown on card. Note 3-day window wins most often.
Graph and value lists now show best window only, not all 7 sessions.
Light theme; graph restyled with gridlines, area fill, price labels on points, rounded volume bars.
Graph final: light theme, split price/volume panels, data labels on graph, no area fill, header not sticky.
Chip states (My List, turnover, sort direction) persist in localStorage key cotrend-chips.
Ranking: score = r x window price change % (negative if r negative, so falling stocks never rank top).
