"""
One-at-a-time parameter sensitivity sweep around the htf1h_cost_aware config,
to check whether its full-period profitability is a robust local optimum or a
lucky pick among the handful of configs tried so far. For each parameter we
hold every other value at the winning config's setting and vary just that one
across a small neighborhood, then re-run the full 2024-2025 backtest.
"""
import pandas as pd
from pathlib import Path
from btc_1m_orderblock_htf_backtest import load_1m_data, OrderBlockScalperHTF, FractionalBacktest, CONFIGS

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


def run_one(data, params):
    bt = FractionalBacktest(
        data, OrderBlockScalperHTF, cash=10_000, commission=COMMISSION,
        margin=1.0, exclusive_orders=True,
    )
    stats = bt.run(**params)
    return {
        "Return_%": stats["Return [%]"],
        "Sharpe": stats["Sharpe Ratio"],
        "PF": stats["Profit Factor"],
        "WinRate_%": stats["Win Rate [%]"],
        "Trades": stats["# Trades"],
    }


if __name__ == "__main__":
    print("Loading 1-minute data...")
    data = load_1m_data()

    rows = []
    print("\n--- baseline (htf1h_cost_aware as-is) ---")
    base_result = run_one(data, BASE_PARAMS)
    rows.append({"param": "(baseline)", "value": BASE_PARAMS, **base_result})
    print(base_result)

    for param, values in GRID.items():
        for v in values:
            if v == BASE_PARAMS[param]:
                continue  # already have the baseline row
            params = dict(BASE_PARAMS)
            params[param] = v
            result = run_one(data, params)
            rows.append({"param": param, "value": v, **result})
            print(f"{param}={v}: {result}")

    df = pd.DataFrame(rows)
    df.to_csv(Path(__file__).parent / "btc_1m_obhtf_sensitivity.csv", index=False)
    print("\nSaved btc_1m_obhtf_sensitivity.csv")
    print(df.to_string(index=False))
