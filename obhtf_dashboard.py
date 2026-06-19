"""
Interactive local dashboard for the order-block HTF strategy
(htf1h_joint_robust), built entirely from already-computed backtest
artifacts. No external platform/account needed -- this is the "better
local visual" alternative to pushing data to QuantConnect.

Panels:
  1. BTC equity curves: joint_robust vs cost_aware vs robust vs buy & hold
  2. ETH equity curves: same comparison
  3. BTC order-block zone visualization (Dec 2025): the actual 1h-structure
     order blocks plotted as shaded rectangles over price, with the
     strategy's real entry/exit markers -- a direct picture of "what is an
     order block and how did this strategy use it."
  4. Stats tables for htf1h_joint_robust on BTC and ETH side by side.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path

from btc_1m_orderblock_htf_backtest import (
    load_1m_data, CONFIGS, _resample_htf, _htf_order_block_events,
)

ROOT = Path(__file__).parent

# TradingView-style dark theme, matching dashboard.py
BG = "rgb(13, 23, 33)"
UP_COLOR = "#26a69a"
DOWN_COLOR = "#ef5350"
GRID = "rgba(255, 255, 255, 0.06)"
TEXT = "rgb(200, 200, 200)"

COMPARE_CONFIGS = ["htf1h_cost_aware", "htf1h_robust", "htf1h_joint_robust"]
FINAL_CONFIG = "htf1h_joint_robust"


def load_eth() -> pd.DataFrame:
    path = ROOT / "eth_1m_data.pkl"
    if path.exists():
        return pd.read_pickle(path)
    files = [
        ROOT / "crypto csv data" / "ETHUSDT data" / "ETHUSDT_2024_minute.Last.txt",
        ROOT / "crypto csv data" / "ETHUSDT data" / "ETHUSDT_2025_minute.Last.txt",
    ]
    frames = []
    for f in files:
        df = pd.read_csv(f, sep=";", header=None, names=["Datetime", "Open", "High", "Low", "Close", "Volume"])
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["Datetime"] = pd.to_datetime(df["Datetime"], format="%Y%m%d %H%M%S")
    df = df.set_index("Datetime").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df[["Open", "High", "Low", "Close", "Volume"]]


def equity_curve_from_trades(trades: pd.DataFrame, data: pd.DataFrame, cash: float = 10_000) -> pd.DataFrame:
    """Reconstruct a step-wise equity curve from a trades CSV (exclusive_orders
    means no overlapping positions, so cumulative realized PnL at each exit
    time is the full picture -- no need to re-run the backtest)."""
    t = trades.sort_values("ExitTime")
    equity = cash + t["PnL"].cumsum()
    curve = pd.concat([
        pd.Series([cash], index=[data.index[0]]),
        pd.Series(equity.values, index=t["ExitTime"].values),
    ])
    return curve[~curve.index.duplicated(keep="last")].sort_index()


def load_trades(asset_prefix: str, config_name: str) -> pd.DataFrame:
    path = ROOT / f"{asset_prefix}_1m_obhtf_trades_{config_name}.csv"
    return pd.read_csv(path, parse_dates=["EntryTime", "ExitTime"])


def compute_zone_rectangles(data_1m: pd.DataFrame, params: dict, window_start, window_end) -> pd.DataFrame:
    """Recompute HTF order-block events and their visible lifetime (creation
    until invalidated-by-close or ob_max_age, whichever first) for plotting.
    Cheap: only scans HTF bars, not the full 1-minute series."""
    idx = data_1m.index
    htf = _resample_htf(data_1m["Open"], data_1m["High"], data_1m["Low"], data_1m["Close"], params["htf_rule"])
    events = _htf_order_block_events(
        htf, params["htf_swing_length"], params["ob_lookback_max"],
        params["impulse_atr_mult"], params["min_ob_range_atr"], params["htf_atr_period"]
        if "htf_atr_period" in params else 14,
        params["htf_rule"],
    )

    close_vals = data_1m["Close"].values
    n = len(idx)
    rows = []
    for e in events:
        start_pos = idx.searchsorted(e["time"])
        if start_pos >= n:
            continue
        end_pos = min(start_pos + params["ob_max_age"], n - 1)
        exit_pos = end_pos
        status = "expired"
        for j in range(start_pos, end_pos + 1):
            c = close_vals[j]
            if e["direction"] == "bull" and c < e["low"]:
                exit_pos, status = j, "invalidated"
                break
            if e["direction"] == "bear" and c > e["high"]:
                exit_pos, status = j, "invalidated"
                break
        start_t, end_t = idx[start_pos], idx[exit_pos]
        if end_t < window_start or start_t > window_end:
            continue
        rows.append({
            "start": max(start_t, window_start), "end": min(end_t, window_end),
            "direction": e["direction"], "low": e["low"], "high": e["high"], "status": status,
        })
    return pd.DataFrame(rows)


def stats_table_trace(trades: pd.DataFrame, data: pd.DataFrame, label: str):
    n = len(trades)
    wins = (trades["PnL"] > 0).sum()
    win_rate = wins / n * 100 if n else 0.0
    gross_win = trades.loc[trades["PnL"] > 0, "PnL"].sum()
    gross_loss = -trades.loc[trades["PnL"] < 0, "PnL"].sum()
    pf = gross_win / gross_loss if gross_loss > 0 else float("nan")
    total_return = trades["PnL"].sum() / 10_000 * 100
    bh_return = (data["Close"].iloc[-1] / data["Close"].iloc[0] - 1) * 100
    avg_hold = (trades["ExitTime"] - trades["EntryTime"]).mean()

    longs = trades[trades["Size"] > 0]
    shorts = trades[trades["Size"] < 0]

    metrics = [
        "Config", "Trades", "Win Rate", "Profit Factor", "Total Return",
        "Buy & Hold Return", "Avg Hold Time", "Long PnL ($)", "Short PnL ($)",
    ]
    values = [
        label, str(n), f"{win_rate:.1f}%", f"{pf:.2f}", f"{total_return:.1f}%",
        f"{bh_return:.1f}%", str(avg_hold).split(".")[0],
        f"{longs['PnL'].sum():,.0f}", f"{shorts['PnL'].sum():,.0f}",
    ]
    return go.Table(
        header=dict(values=["Metric", "Value"], fill_color="rgb(40,40,40)", align="left",
                    font=dict(size=10, color="white"), height=22),
        cells=dict(values=[metrics, values], fill_color=[["rgb(30,30,30)", "rgb(35,35,35)"]],
                   align="left", font=dict(size=10, color=TEXT), height=20),
        columnwidth=[0.55, 0.45],
    )


def main():
    print("Loading data...")
    btc = load_1m_data()
    eth = load_eth()

    btc_trades = {c: load_trades("btc", c) for c in COMPARE_CONFIGS}
    eth_trades = {c: load_trades("eth", c) for c in COMPARE_CONFIGS}

    fig = make_subplots(
        rows=3, cols=2,
        row_heights=[0.28, 0.50, 0.22],
        specs=[
            [{"type": "xy"}, {"type": "xy"}],
            [{"type": "xy", "colspan": 2}, None],
            [{"type": "table"}, {"type": "table"}],
        ],
        subplot_titles=(
            "BTC Equity Curves (2024-2025)", "ETH Equity Curves (2024-2025)",
            "BTC Order Blocks in Action -- December 2025 (1h structure, 1m entries)",
            "", "htf1h_joint_robust -- BTC", "htf1h_joint_robust -- ETH",
        ),
        vertical_spacing=0.07, horizontal_spacing=0.06,
    )

    # --- Equity curves (rows 1) ---
    colors = {"htf1h_cost_aware": "#888888", "htf1h_robust": "#e0a030", "htf1h_joint_robust": "#26a69a"}
    for asset_col, (data, trades_dict) in enumerate([(btc, btc_trades), (eth, eth_trades)], start=1):
        bh_full = data["Close"] / data["Close"].iloc[0] * 10_000
        bh = bh_full.resample("4h").last().dropna()
        fig.add_trace(go.Scatter(x=bh.index, y=bh.values, name="Buy & Hold", line=dict(color="#555", dash="dot"),
                                  legendgroup="bh", showlegend=(asset_col == 1)),
                      row=1, col=asset_col)
        for cfg_name in COMPARE_CONFIGS:
            curve = equity_curve_from_trades(trades_dict[cfg_name], data)
            fig.add_trace(go.Scatter(x=curve.index, y=curve.values, name=cfg_name,
                                      line=dict(color=colors[cfg_name]),
                                      legendgroup=cfg_name, showlegend=(asset_col == 1)),
                          row=1, col=asset_col)

    # --- Order block zone visualization (row 2) ---
    window_start = pd.Timestamp("2025-12-01")
    window_end = pd.Timestamp("2025-12-31 23:59:59")
    display = btc[(btc.index >= window_start) & (btc.index <= window_end)]
    display_15m = display.resample("15min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()

    fig.add_trace(
        go.Candlestick(
            x=display_15m.index, open=display_15m["Open"], high=display_15m["High"],
            low=display_15m["Low"], close=display_15m["Close"], name="BTC 15m",
            increasing_line_color=UP_COLOR, decreasing_line_color=DOWN_COLOR,
            showlegend=False,
        ),
        row=2, col=1,
    )

    params = CONFIGS[FINAL_CONFIG]["params"]
    zones = compute_zone_rectangles(btc, params, window_start, window_end)
    for _, z in zones.iterrows():
        fill = "rgba(38,166,154,0.18)" if z["direction"] == "bull" else "rgba(239,83,80,0.18)"
        line_color = UP_COLOR if z["direction"] == "bull" else DOWN_COLOR
        fig.add_shape(
            type="rect", x0=z["start"], x1=z["end"], y0=z["low"], y1=z["high"],
            line=dict(color=line_color, width=1, dash="dot" if z["status"] == "expired" else "solid"),
            fillcolor=fill, row=2, col=1,
        )

    trades_window = btc_trades[FINAL_CONFIG]
    trades_window = trades_window[(trades_window["EntryTime"] >= window_start) & (trades_window["EntryTime"] <= window_end)]
    longs = trades_window[trades_window["Size"] > 0]
    shorts = trades_window[trades_window["Size"] < 0]

    for side_trades, symbol, color, name in [
        (longs, "triangle-up", UP_COLOR, "Long Entry"), (shorts, "triangle-down", DOWN_COLOR, "Short Entry"),
    ]:
        if len(side_trades):
            fig.add_trace(go.Scatter(x=side_trades["EntryTime"], y=side_trades["EntryPrice"], mode="markers",
                                      marker=dict(symbol=symbol, size=11, color=color, line=dict(width=1, color="white")),
                                      name=name, legendgroup=name),
                          row=2, col=1)
    if len(trades_window):
        win = trades_window[trades_window["PnL"] > 0]
        loss = trades_window[trades_window["PnL"] <= 0]
        for t, color, name in [(win, UP_COLOR, "Win Exit"), (loss, DOWN_COLOR, "Loss Exit")]:
            if len(t):
                fig.add_trace(go.Scatter(x=t["ExitTime"], y=t["ExitPrice"], mode="markers",
                                          marker=dict(symbol="circle", size=7, color=color, line=dict(width=1, color="white")),
                                          name=name, legendgroup=name),
                              row=2, col=1)

    # --- Stats tables (row 3) ---
    fig.add_trace(stats_table_trace(btc_trades[FINAL_CONFIG], btc, FINAL_CONFIG), row=3, col=1)
    fig.add_trace(stats_table_trace(eth_trades[FINAL_CONFIG], eth, FINAL_CONFIG), row=3, col=2)

    fig.update_layout(
        title_text="Order Block HTF Strategy Dashboard -- htf1h_joint_robust",
        title_x=0.5, title_font=dict(size=20, color="white"),
        height=1500, template="plotly_dark",
        paper_bgcolor=BG, plot_bgcolor=BG,
        font=dict(color=TEXT, family="Arial, sans-serif"),
        legend=dict(bgcolor="rgba(0,0,0,0.5)", font=dict(size=10)),
        xaxis3_rangeslider_visible=False,
    )
    for r, c in [(1, 1), (1, 2), (2, 1)]:
        fig.update_xaxes(gridcolor=GRID, row=r, col=c)
        fig.update_yaxes(gridcolor=GRID, row=r, col=c)
    fig.update_yaxes(title_text="Equity ($)", row=1, col=1)
    fig.update_yaxes(title_text="Price ($)", row=2, col=1, side="right")
    fig.update_xaxes(rangeslider_visible=False, row=2, col=1)

    out = ROOT / "obhtf_dashboard.html"
    fig.write_html(str(out), include_plotlyjs="cdn", config={"displayModeBar": True, "displaylogo": False})
    print(f"Saved dashboard: {out}")


if __name__ == "__main__":
    main()
