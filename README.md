# Backtest Report

See what a strategy looks like before and after trading costs. Give it a CSV of trades and it creates a one-page report with an equity curve, win rate, profit factor and drawdown.

![Report](report.png)

The sample trades are randomly generated. They are not real trading results.

## Use it

```
pip install pandas matplotlib
python report.py sample_trades.csv --capital 10000 --fee 0.05 --slippage 0.02
```

The CSV needs these columns: `exit_time, side, entry, exit, qty`. Fee and slippage are percentages per side. Drawdown is measured on closed trades.

Run the check with `python test_report.py`.
