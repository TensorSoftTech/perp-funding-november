#!/usr/bin/env python3
"""Addenda for the November funding note (stdlib + matplotlib).

Builds, from files already in data/ plus one public price endpoint:
  data/btc_price_daily_nov2026.csv        Coinbase Exchange BTC-USD daily candles (public, keyless)
  data/btc_carry_after_fees_nov2026.csv   long-HL / short-X BTC carry, gross vs net of taker fees
  data/oct_vs_nov_btc_by_venue.csv        Oct 23-30 study rows vs November means
  charts/funding_vs_btc_price.png         BTC close and majors funding index, stacked panels

Run from the pack root:  python3 scripts/make_addenda.py [--offline]
--offline reuses data/btc_price_daily_nov2026.csv instead of calling Coinbase.
"""
import csv
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA, CHARTS = ROOT / "data", ROOT / "charts"

# house style, sampled from the existing charts in this pack
SURFACE, FIG, GRID = "#fafbfc", "#ffffff", "#e8eaef"
TEAL, INK, TICK, ACCENT = "#0f766e", "#1a1f2e", "#5c6578", "#b45309"


def read(name):
    with open(DATA / name, newline="") as f:
        return list(csv.DictReader(f))


def write(name, header, rows):
    with open(DATA / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ---------------------------------------------------------------- BTC price
def btc_prices(offline):
    out = DATA / "btc_price_daily_nov2026.csv"
    if offline:
        return [(dt.date.fromisoformat(r["d"]), float(r["close"])) for r in read(out.name)]
    url = ("https://api.exchange.coinbase.com/products/BTC-USD/candles"
           "?granularity=86400&start=2026-11-01T00:00:00Z&end=2026-11-30T23:59:59Z")
    req = urllib.request.Request(url, headers={"User-Agent": "research-pack/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        candles = json.load(r)  # [time, low, high, open, close, volume]
    rows = sorted(
        (dt.datetime.fromtimestamp(c[0], dt.timezone.utc).date(), c[3], c[2], c[1], c[4])
        for c in candles
    )
    rows = [r for r in rows if r[0].month == 11 and r[0].year == 2026]
    assert len(rows) == 30, f"expected 30 November candles, got {len(rows)}"
    write(out.name, ["d", "open", "high", "low", "close", "source"],
          [(d.isoformat(), o, h, lo, c, "coinbase-exchange BTC-USD 1d") for d, o, h, lo, c in rows])
    return [(d, c) for d, _, _, _, c in rows]


# ---------------------------------------------------------------- chart
def chart(prices):
    idx = [(dt.date.fromisoformat(r["d"]), float(r["index_apr"]))
           for r in read("daily_funding_index_nov2026.csv")]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True, dpi=150,
                                   gridspec_kw={"height_ratios": [1, 1], "hspace": 0.12})
    fig.patch.set_facecolor(FIG)
    for ax in (ax1, ax2):
        ax.set_facecolor(SURFACE)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(GRID)
        ax.tick_params(colors=TICK, labelsize=9, length=0)

    d, p = zip(*prices)
    ax1.plot(d, [x / 1000 for x in p], color=INK, linewidth=2)
    ax1.set_ylabel("BTC close ($k)", color=INK, fontsize=9)
    ax1.annotate(f"{p[0]/1000:.1f}k", (d[0], p[0] / 1000), xytext=(4, 6),
                 textcoords="offset points", color=TICK, fontsize=8)
    ax1.annotate(f"{p[-1]/1000:.1f}k  ({p[-1]/p[0]-1:+.0%})".replace("-", "\u2212"), (d[-1], p[-1] / 1000),
                 xytext=(-70, 10), textcoords="offset points", color=TICK, fontsize=8)

    di, v = zip(*idx)
    ax2.plot(di, v, color=TEAL, linewidth=2)
    ax2.fill_between(di, v, 0, color=TEAL, alpha=0.14, linewidth=0)
    ax2.axhline(0, color=TICK, linewidth=0.8, linestyle="--")
    ax2.set_ylabel("Majors funding index, OI-wtd APR (%)", color=INK, fontsize=9)
    ax2.set_ylim(-1, max(v) + 1.5)
    lo = min(idx, key=lambda t: t[1])
    ax2.scatter([lo[0]], [lo[1]], color=ACCENT, s=28, zorder=3)
    ax2.annotate(f"{lo[0]:%b %d}: {lo[1]:.1f}%, month low, still above zero", lo,
                 xytext=(dt.date(2026, 11, 13), max(v) - 0.6), textcoords="data",
                 color=ACCENT, fontsize=8,
                 arrowprops={"arrowstyle": "-", "color": ACCENT, "linewidth": 0.8})
    ax2.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))

    fig.suptitle("BTC fell 24%; funding never closed a day negative — November 2026",
                 color=INK, fontsize=12, fontweight="bold", y=0.97)
    fig.text(0.01, 0.01, "Price: Coinbase Exchange BTC-USD daily close. Funding: Tensorsoft perp panel, "
             "OI-weighted across 10 majors, 12–17 venues.", color=TICK, fontsize=7)
    fig.savefig(CHARTS / "funding_vs_btc_price.png", facecolor=FIG, bbox_inches="tight")


# ---------------------------------------------------------------- carry after fees
FEES = (0.0002, 0.00035, 0.0005)  # taker fee per fill, as a fraction of notional


def carry():
    """Hold all month: long BTC on Hyperliquid (the cheapest deep book), short the
    same notional on venue X. Funding earned = APR_X - APR_HL on the notional.
    Fees: 4 taker fills (open + close, both legs) over one month, annualized x12.
    Slippage, spot/basis drift between venues, margin cost and venue risk ignored."""
    rows = {r["venue"]: r for r in read("btc_oi_concentration_nov2026.csv")}
    hl = float(rows["hyperliquid"]["apr_avg"])
    out = []
    for v, r in rows.items():
        oi = float(r["oi_avg_m"])
        if v == "hyperliquid" or oi < 20:
            continue
        gross = float(r["apr_avg"]) - hl
        net = [gross - 4 * f * 12 * 100 for f in FEES]
        out.append((v, round(oi, 1), round(float(r["apr_avg"]), 2), round(gross, 2),
                    *(round(x, 2) for x in net)))
    out.sort(key=lambda t: -t[3])
    write("btc_carry_after_fees_nov2026.csv",
          ["short_venue", "short_venue_oi_m", "short_venue_apr", "gross_pp_vs_hl_long",
           "net_pp_fee_2bp", "net_pp_fee_3_5bp", "net_pp_fee_5bp"], out)
    return hl, out


# ---------------------------------------------------------------- Oct vs Nov
# BTC rows copied from "Perpetual funding rates: a week of divergent signals"
# (tensorsoft.tech, 2026-10-30; window Oct 23 05:45 -> Oct 30 05:45 UTC).
# feed -> (Oct OI at window end $M, Oct 7-day avg APR %). That study notes its
# figures came from a supplied report and were not independently re-derived.
OCT = {
    "hyperliquid": (3365.29, 10.1), "lighter": (165.09, 10.0), "grvt": (196.56, 10.0),
    "variational": (82.89, 9.8), "pacifica": (37.2, 11.0), "nado": (22.1, 8.6),
    "arcus": (16.54, 9.8), "polymarket-perps": (12.87, 11.0), "ondo": (5.27, 10.8),
    "phoenix": (2.56, 15.4),
}


def oct_vs_nov():
    nov = {r["venue"]: r for r in read("btc_oi_concentration_nov2026.csv")}
    out = []
    for v, (oi_o, apr_o) in OCT.items():
        n = nov[v]
        apr_n = float(n["apr_avg"])
        out.append((v, oi_o, round(float(n["oi_avg_m"]), 1), apr_o, round(apr_n, 2),
                    round(apr_n - apr_o, 2), round(float(n["apr_med"]), 2)))
    write("oct_vs_nov_btc_by_venue.csv",
          ["venue", "oct_oi_end_m", "nov_oi_avg_m", "oct_apr_avg_7d", "nov_apr_avg",
           "change_pp", "nov_apr_med"], out)
    return out


if __name__ == "__main__":
    prices = btc_prices("--offline" in sys.argv)
    chart(prices)
    hl, c = carry()
    print(f"HL long leg {hl:.2f}%")
    for r in c:
        print(r)
    for r in oct_vs_nov():
        print(r)
