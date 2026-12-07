# Perp funding across venues — November 2026

Publish pack for tensorsoft.tech field note.

## Layout
- `study.md` — article (publish-oriented; **gitignored** — kept local / shipped to the site separately)
- `data/*.csv` — numbers behind every table (site-safe: aggregates only, no raw tick)
- `charts/*.png` — figures referenced from the study
- `scripts/make_addenda.py` — rebuilds the BTC price file, carry-after-fees table, Oct-vs-Nov table and `funding_vs_btc_price.png` (matplotlib; `--offline` skips the Coinbase call)
- `MANIFEST.sha256` — checksums for `data/`, `charts/`, `scripts/`, and this README (not `study.md`)

## Window
2026-11-01 → 2026-11-30 UTC. 26 feeds, **3,636 feed-markets** in `venue_summary` (a market on two feeds counts twice), 5.3M snapshots.

## Cuts (all applied before any average)
1. status filter: `(status IS NULL OR status NOT IN ('OFFLINE','inactive','postOnly'))`
2. glitch filter: `abs(funding_rate_apr) <= 1` (still admits ±99% prints; some snapshot files skip this)
3. feed families consolidated in the study tables: `hyperliquid*` → hyperliquid, `lighter*` → lighter (CSVs may still list endpoint feeds separately)
4. dispersion stats exclude books with avg OI < $1M

## Week buckets (UTC)
wk1 = Nov 1–7 · wk2 = Nov 8–14 · wk3 = Nov 15–21 · wk4 = Nov 22–30

## Note on class names
In `daily_rwa_vs_crypto_nov2026.csv`, class `rwa_commodity` = **full RWA shelf (tokenized equities + commodities)**, not commodities alone. Same mix in `equity_perps_nov2026.csv` (OI column `oi_usd` is in USD).

## Free vs paid (site policy)
| Data | Site |
|---|---|
| Nov daily index + monthly venue tables + charts | free (this pack) |
| Full tick history, per-market hourly, lookbacks > 90d | API (free = latest, paid = depth) |

## Related
- `../tokenized-equities-issuer-perp-map/` — equity book list / issuer map used for RWA coverage (not yet on the site)
- Predecessor: https://tensorsoft.tech/research/perp-funding-rates-7-day-study (Oct 23–30 week; compared in study §2.3)
