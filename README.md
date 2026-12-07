# Perp funding across venues — November 2026

Publish pack for tensorsoft.tech field note.

## Layout
- `study.md` — article (publish-oriented)
- `data/*.csv` — numbers behind every table (site-safe: aggregates only, no raw tick)
- `charts/*.png` — figures referenced from the study
- `MANIFEST.sha256` — checksums

## Window
2026-11-01 → 2026-11-30 UTC. 26 feeds, ~1,460 markets, 5.3M snapshots.

## Cuts (all applied before any average)
1. status filter: `(status IS NULL OR status NOT IN ('OFFLINE','inactive','postOnly'))`
2. glitch filter: `abs(funding_rate_apr) <= 1`
3. feed families consolidated in the study tables: `hyperliquid*` → hyperliquid, `lighter*` → lighter (CSVs may still list endpoint feeds separately)
4. dispersion stats exclude books with avg OI < $1M

## Week buckets (UTC)
wk1 = Nov 1–7 · wk2 = Nov 8–14 · wk3 = Nov 15–21 · wk4 = Nov 22–30

## Free vs paid (site policy)
| Data | Site |
|---|---|
| Nov daily index + monthly venue tables + charts | free (this pack) |
| Full tick history, per-market hourly, lookbacks > 90d | API (free = latest, paid = depth) |

## Note on class names
In `daily_rwa_vs_crypto_nov2026.csv`, class `rwa_commodity` = **full RWA shelf (tokenized equities + commodities)**, not commodities alone.

## Related
- `../tokenized-equities-issuer-perp-map/` — equity book list / issuer map used for RWA coverage
