"""Turn a CSV of trades into a before-and-after-costs performance report.

CSV columns: exit_time, side (long/short), entry, exit, qty
Usage: python report.py trades.csv --capital 10000 --fee 0.05 --slippage 0.02
Fee and slippage are percentages charged on both entry and exit.
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COLUMNS = ["exit_time", "side", "entry", "exit", "qty"]


def load(path):
    df = pd.read_csv(path)
    missing = [c for c in COLUMNS if c not in df]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    if df.empty:
        raise ValueError("The CSV has no trades")
    df["exit_time"] = pd.to_datetime(df["exit_time"])
    df["side"] = df["side"].astype(str).str.strip().str.lower()
    if not df["side"].isin(["long", "short"]).all():
        raise ValueError("side must be 'long' or 'short'")
    for c in ("entry", "exit", "qty"):
        df[c] = pd.to_numeric(df[c])
        if not (np.isfinite(df[c]) & (df[c] > 0)).all():
            raise ValueError(f"{c} must be a positive number in every row")
    if df["exit_time"].isna().any():
        raise ValueError("exit_time is missing in at least one row")
    return df.sort_values("exit_time", kind="stable").reset_index(drop=True)


def add_pnl(df, fee, slippage):
    direction = np.where(df["side"] == "long", 1, -1)
    df["gross"] = direction * (df["exit"] - df["entry"]) * df["qty"]
    df["cost"] = (df["entry"] + df["exit"]) * df["qty"] * (fee + slippage) / 100
    df["net"] = df["gross"] - df["cost"]
    return df


def stats(pnl, capital):
    equity = np.concatenate([[capital], capital + pnl.cumsum()])
    peak = np.maximum.accumulate(equity)
    wins, losses = pnl[pnl > 0].sum(), -pnl[pnl < 0].sum()
    return {
        "Net result": f"{pnl.sum():+,.0f}",
        "Return": f"{pnl.sum() / capital:+.1%}",
        "Win rate": f"{(pnl > 0).mean():.0%}",
        "Profit factor": f"{wins / losses:.2f}" if losses else "n/a",
        "Max drawdown": f"{((equity - peak) / peak).min():.1%}",
    }


def draw(df, capital, title, out):
    before, after = stats(df["gross"], capital), stats(df["net"], capital)
    fig, (ax, side) = plt.subplots(1, 2, figsize=(14, 7), width_ratios=[2.3, 1], facecolor="white")
    fig.suptitle(title, x=0.06, ha="left", fontsize=20, fontweight="bold")
    for col, label, color in (("gross", "Before costs", "#94a3b8"), ("net", "After fees and slippage", "#0f766e")):
        ax.plot(range(len(df) + 1), np.concatenate([[capital], capital + df[col].cumsum()]), label=label, color=color, lw=2.4)
    ax.axhline(capital, color="#cbd5e1", lw=1, ls="--")
    ax.set(xlabel="Trade number", ylabel="Account value")
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, fontsize=12, loc="upper left")
    side.axis("off")
    rows = [["Trades", len(df), len(df)]] + [[k, before[k], after[k]] for k in before]
    rows.append(["Total costs", "-", f"{df['cost'].sum():,.0f}"])
    table = side.table(rows, colLabels=["", "Before", "After"], loc="center", cellLoc="right", colWidths=[0.44, 0.28, 0.28], edges="horizontal")
    table.auto_set_font_size(False)
    table.set_fontsize(13)
    table.scale(1, 2.5)
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor("#e2e8f0")
        if c == 0:
            cell.set_text_props(ha="left")
        if r == 0 or c == 2:
            cell.set_text_props(fontweight="bold")
    fig.tight_layout(rect=(0.02, 0.02, 0.98, 0.95))
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return before, after


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv")
    p.add_argument("--capital", type=float, default=10000)
    p.add_argument("--fee", type=float, default=0.05, help="percent per side")
    p.add_argument("--slippage", type=float, default=0.02, help="percent per side")
    p.add_argument("--title", default="Backtest Report")
    p.add_argument("--out", default="report.png")
    a = p.parse_args()
    if a.capital <= 0 or a.fee < 0 or a.slippage < 0:
        p.error("capital must be positive; fee and slippage cannot be negative")
    try:
        df = add_pnl(load(a.csv), a.fee, a.slippage)
    except (OSError, ValueError) as e:
        p.error(str(e))
    before, after = draw(df, a.capital, a.title, a.out)
    for k in before:
        print(f"{k:<15}{before[k]:>12}{after[k]:>12}")
    print(f"Saved {a.out}")


if __name__ == "__main__":
    main()
