import pandas as pd

from report import add_pnl, stats


def test_costs_and_direction():
    df = add_pnl(pd.DataFrame({"side": ["long", "short"], "entry": [100.0, 100.0], "exit": [110.0, 110.0], "qty": [1.0, 1.0]}), 0.05, 0.05)
    assert df["gross"].tolist() == [10, -10]
    assert df["cost"].round(6).tolist() == [0.21, 0.21]
    s = stats(df["gross"], 100)
    assert (s["Win rate"], s["Profit factor"], s["Max drawdown"]) == ("50%", "1.00", "-9.1%")


if __name__ == "__main__":
    test_costs_and_direction()
    print("ok")
