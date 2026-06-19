"""
Joint BTC + ETH parameter sensitivity sweep.

The earlier BTC-only sweep found a "robust" direction (rr=2.0, cooldown_bars=60,
min_risk_to_cost=10.0) that looked clean in BTC's own parameter neighborhood,
but it underperformed the plainer htf1h_cost_aware config when tested
unchanged on ETH -- a sign it was overfit to BTC's specific 2-year sample
rather than a generalizable improvement.

This script redoes the one-at-a-time sweep around htf1h_cost_aware (the more
honestly general baseline), but scores each candidate on BOTH assets and
keeps the worse of the two (a minimax criterion), since a real structural
edge should hold up on both, not trade off one against the other.
"""
import pandas as pd
from pathlib import Path
from btc_1m_orderblock_htf_backtest import load_1m_data, OrderBlockScalperHTF, FractionalBacktest, CONFIGS

ETH_FILES = [
    Path("crypto csv data/ETHUSDT data/ETHUSDT_2024_minute.Last.txt"),
    Path("crypto csv data/ETHUSDT data/ETHUSDT_2025_minute.Last.txt"),
]


def load_eth():
    frames = []
    for f in ETH_FILES:
        df = pd.read_csv(f, sep=";", header=None, names=["Datetime", "Open", "High", "Low", "Close", "Volume"])
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["Datetime"] = pd.to_datetime(df["Datetime"], format="%Y%m%d %H%M%S")
    df = df.set_index("Datetime").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df[["Open", "High", "Low", "Close", "Volume"]]


BASE_PARAMS = dict(CONFIGS["htf1h_cost_aware"]["params"])
COMMISSION = CONFIGS["htf1h_cost_aware"]["commission"]

GRID = {
    "htf_swing_length": [1, 2, 3, 4],
    "rr": [1.2, 1.5, 1.8, 2.0],
    "impulse_atr_mult": [0.5, 0.75, 1.0, 1.25, 1.5],
    "min_ob_range_atr": [0.0, 0.15, 0.3, 0.45],
    "atr_buffer_mult": [0.5, 0.75, 1.0, 1.25],
    "min_risk_to_cost": [3.0, 5.0, 7.0, 10.0],
    "cooldown_bars": [0, 15, 30, 60],
}


def run_one(data, params, commission=COMMISSION):
    bt = FractionalBacktest(data, OrderBlockScalperHTF, cash=10_000, commission=commission, margin=1.0, exclusive_orders=True)
    stats = bt.run(**params)
    return {
        "Return_%": stats["Return [%]"],
        "Sharpe": stats["Sharpe Ratio"],
        "PF": stats["Profit Factor"],
        "Trades": stats["# Trades"],
    }


if __name__ == "__main__":
    print("Loading data...")
    btc = load_1m_data()
    eth = load_eth()

    rows = []

    def evaluate(label, params):
        b = run_one(btc, params)
        e = run_one(eth, params)
        row = {
            "param": label[0], "value": label[1],
            "BTC_Return_%": b["Return_%"], "BTC_Sharpe": b["Sharpe"], "BTC_PF": b["PF"],
            "ETH_Return_%": e["Return_%"], "ETH_Sharpe": e["Sharpe"], "ETH_PF": e["PF"],
            "min_Sharpe": min(b["Sharpe"], e["Sharpe"]),
            "both_positive": (b["Return_%"] > 0) and (e["Return_%"] > 0),
        }
        rows.append(row)
        print(f"{label}: BTC ret={b['Return_%']:.1f}% sharpe={b['Sharpe']:.2f} | "
              f"ETH ret={e['Return_%']:.1f}% sharpe={e['Sharpe']:.2f} | "
              f"min_sharpe={row['min_Sharpe']:.2f} both+={row['both_positive']}")

    evaluate(("(baseline)", "htf1h_cost_aware"), BASE_PARAMS)

    for param, values in GRID.items():
        for v in values:
            if v == BASE_PARAMS[param]:
                continue
            params = dict(BASE_PARAMS)
            params[param] = v
            evaluate((param, v), params)

    df = pd.DataFrame(rows)
    df.to_csv(Path(__file__).parent / "btc_eth_joint_sensitivity.csv", index=False)
    print("\nSaved btc_eth_joint_sensitivity.csv")
    print(df.sort_values("min_Sharpe", ascending=False).to_string(index=False))
