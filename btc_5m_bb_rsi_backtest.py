"""
BTC/USDT 5-minute Bollinger Bands + RSI mean-reversion backtest, long & short.

Data: BTCUSDT 1-minute bars for 2024-01-01 -> 2025-12-31 (the most recent
2 full years available in `crypto csv data/BTCUSDT data`), resampled to 5-minute OHLCV.

Strategy:
  - Long entry:  Close < lower Bollinger Band  AND RSI < oversold threshold
  - Short entry: Close > upper Bollinger Band  AND RSI > overbought threshold
  - Exit:        price reverts to the middle band (SMA) OR RSI crosses back through 50
  - Protective stop: ATR-based, set at order time, in case the move keeps trending
    instead of reverting.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pathlib import Path
from backtesting import Backtest, Strategy
from backtesting._util import patch


class FractionalBacktest(Backtest):
    """
    Local copy of `backtesting.lib.FractionalBacktest`, fixed for backtesting.py
    0.6.5 + numpy 2.x: the upstream version does `indicator /= fractional_unit` on
    a read-only indicator array, which raises ValueError. We toggle `writeable`
    around the in-place division instead of skipping it, so plotted indicator
    overlays still rescale back to real price units.
    """

    def __init__(self, data, *args, fractional_unit=1 / 100e6, **kwargs):
        self._fractional_unit = fractional_unit
        self._full_price_data = data.copy(deep=False)
        scaled = data.copy(deep=False)
        for col in ("Open", "High", "Low", "Close"):
            scaled[col] = scaled[col] * fractional_unit
        scaled["Volume"] = scaled["Volume"] / fractional_unit
        self._scaled_data = scaled
        super().__init__(data, *args, **kwargs)

    def run(self, **kwargs):
        with patch(self, "_data", self._scaled_data):
            result = super().run(**kwargs)

        trades = result["_trades"]
        trades["Size"] *= self._fractional_unit
        trades[["EntryPrice", "ExitPrice", "TP", "SL"]] /= self._fractional_unit

        for indicator in result["_strategy"]._indicators:
            if indicator._opts["overlay"]:
                was_writeable = indicator.flags.writeable
                indicator.flags.writeable = True
                indicator /= self._fractional_unit
                indicator.flags.writeable = was_writeable

        return result

DATA_DIR = Path(__file__).parent / "crypto csv data" / "BTCUSDT data"
FILES = [
    DATA_DIR / "BTCUSDT_2024_minute.Last.txt",
    DATA_DIR / "BTCUSDT_2025_minute.Last (1).txt",
]


def load_5m_data() -> pd.DataFrame:
    frames = []
    for f in FILES:
        df = pd.read_csv(
            f,
            sep=";",
            header=None,
            names=["Datetime", "Open", "High", "Low", "Close", "Volume"],
        )
        frames.append(df)

    df = pd.concat(frames, ignore_index=True)
    df["Datetime"] = pd.to_datetime(df["Datetime"], format="%Y%m%d %H%M%S")
    df = df.set_index("Datetime").sort_index()
    df = df[~df.index.duplicated(keep="last")]

    ohlc = df.resample("5min").agg(
        {
            "Open": "first",
            "High": "max",
            "Low": "min",
            "Close": "last",
            "Volume": "sum",
        }
    ).dropna()

    return ohlc


def _rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss
    return 100 - 100 / (1 + rs)


def _atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1
    ).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False).mean()


class BBRsiMeanReversion(Strategy):
    bb_period = 20
    bb_std = 2.0
    rsi_period = 14
    rsi_oversold = 30
    rsi_overbought = 70
    rsi_exit = 50
    atr_period = 14
    atr_mult = 2.5
    position_size = 0.95  # fraction of equity per trade
    cooldown_bars = 0  # minimum bars to wait after an exit before re-entering

    def init(self):
        close = pd.Series(self.data.Close)
        high = pd.Series(self.data.High)
        low = pd.Series(self.data.Low)

        sma = close.rolling(self.bb_period).mean()
        std = close.rolling(self.bb_period).std()

        self.mid = self.I(lambda: sma, name="BB_mid")
        self.upper = self.I(lambda: sma + self.bb_std * std, name="BB_upper")
        self.lower = self.I(lambda: sma - self.bb_std * std, name="BB_lower")
        self.rsi = self.I(_rsi, close, self.rsi_period, name="RSI")
        self.atr = self.I(_atr, high, low, close, self.atr_period, name="ATR")

    def next(self):
        price = self.data.Close[-1]

        if np.isnan(self.lower[-1]) or np.isnan(self.rsi[-1]) or np.isnan(self.atr[-1]):
            return

        if not self.position:
            if self.cooldown_bars and self.closed_trades:
                bars_since_exit = len(self.data.Close) - self.closed_trades[-1].exit_bar
                if bars_since_exit < self.cooldown_bars:
                    return
            if price < self.lower[-1] and self.rsi[-1] < self.rsi_oversold:
                sl = price - self.atr_mult * self.atr[-1]
                self.buy(size=self.position_size, sl=sl)
            elif price > self.upper[-1] and self.rsi[-1] > self.rsi_overbought:
                sl = price + self.atr_mult * self.atr[-1]
                self.sell(size=self.position_size, sl=sl)
        elif self.position.is_long:
            if price >= self.mid[-1] or self.rsi[-1] > self.rsi_exit:
                self.position.close()
        elif self.position.is_short:
            if price <= self.mid[-1] or self.rsi[-1] < self.rsi_exit:
                self.position.close()


CONFIGS = {
    "baseline": dict(),
    "tuned": dict(
        bb_std=2.5,
        rsi_oversold=20,
        rsi_overbought=80,
        cooldown_bars=12,  # 1 hour at 5m bars
    ),
}


if __name__ == "__main__":
    print("Loading and resampling data...")
    data = load_5m_data()
    print(f"Loaded {len(data):,} 5-minute bars: {data.index.min()} -> {data.index.max()}")

    bt = FractionalBacktest(
        data,
        BBRsiMeanReversion,
        cash=10_000,
        commission=0.0006,  # ~0.06% per fill, approximates futures taker fee + slippage
        margin=1.0,         # no leverage
        exclusive_orders=True,
    )

    all_stats = {}
    for name, params in CONFIGS.items():
        stats = bt.run(**params)
        all_stats[name] = stats

        print("\n" + "=" * 60)
        print(f"CONFIG: {name}  {params}")
        print("=" * 60)
        print(stats)

        trades = stats["_trades"]
        trades.to_csv(Path(__file__).parent / f"btc_5m_bb_rsi_trades_{name}.csv", index=False)

        with open(Path(__file__).parent / f"btc_5m_bb_rsi_results_{name}.txt", "w") as f:
            f.write(f"CONFIG: {name}  {params}\n\n")
            f.write(str(stats))

        bt.plot(
            filename=str(Path(__file__).parent / f"btc_5m_bb_rsi_backtest_{name}.html"),
            open_browser=False,
        )

    fig, ax = plt.subplots(figsize=(11, 6))
    buy_hold = data["Close"] / data["Close"].iloc[0] * 10_000
    ax.plot(buy_hold.index, buy_hold.values, label="Buy & Hold BTC", color="gray", linestyle="--")
    for name, stats in all_stats.items():
        eq = stats["_equity_curve"]["Equity"]
        ax.plot(eq.index, eq.values, label=f"{name} (Return {stats['Return [%]']:.1f}%)")
    ax.set_title("BTC 5m BB+RSI Mean Reversion vs Buy & Hold (2024-2025)")
    ax.set_ylabel("Equity ($, start = $10,000)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(Path(__file__).parent / "btc_5m_bb_rsi_equity_curves.png", dpi=130)

    print("\nSaved per-config results/trades/plots for:", ", ".join(CONFIGS))
    print("Saved comparison chart: btc_5m_bb_rsi_equity_curves.png")
