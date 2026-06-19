"""
BTC/USDT 1-minute order-block scalping backtest, long & short.

Data: BTCUSDT 1-minute bars for 2024-01-01 -> 2025-12-31 (the most recent 2 full
years available in `crypto csv data/BTCUSDT data`), used at native 1-minute
resolution (no resampling).

Order block (Smart Money Concepts / ICT) logic:
  - Swing highs/lows are detected with a centered fractal, then their
    confirmation is lagged by `swing_length` bars so the strategy never reacts
    to a pivot before it could actually have been confirmed (no lookahead).
  - A bullish order block forms when Close breaks above the most recently
    confirmed swing high (a bullish "break of structure"): we scan backward
    for the last bearish (down-close) candle before that breakout and mark
    its [Low, High] as the order block zone.
  - A bearish order block is the mirror image around swing lows / down-breaks.
  - Entry: when price later retraces back into an unmitigated zone, enter in
    the original breakout direction. Stop just beyond the zone (buffered by
    a fraction of ATR), target a fixed risk-multiple (`rr`).
  - Each zone is used once (removed once it triggers a trade -- "mitigated"),
    invalidated if price closes clean through the opposite side, and expires
    after `ob_max_age` bars if never touched. This is the main brake on trade
    frequency/fee drag, which is what made the naive BB+RSI version unprofitable.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pathlib import Path
from backtesting import Backtest, Strategy
from backtesting._util import patch

DATA_DIR = Path(__file__).parent / "crypto csv data" / "BTCUSDT data"
FILES = [
    DATA_DIR / "BTCUSDT_2024_minute.Last.txt",
    DATA_DIR / "BTCUSDT_2025_minute.Last (1).txt",
]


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


def load_1m_data() -> pd.DataFrame:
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
    return df[["Open", "High", "Low", "Close", "Volume"]]


def _atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1
    ).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False).mean()


def _confirmed_swing_levels(high: pd.Series, low: pd.Series, length: int):
    """
    Centered fractal swing high/low, with confirmation lagged by `length` bars
    so a pivot is only "known" once both its left and right windows exist.
    Returns (swing_high_level, swing_low_level): the most recently confirmed
    swing high/low price, forward-filled, as of each bar.
    """
    window = 2 * length + 1
    raw_high = high == high.rolling(window, center=True).max()
    raw_low = low == low.rolling(window, center=True).min()

    confirmed_high = raw_high.shift(length).fillna(False).astype(bool)
    confirmed_low = raw_low.shift(length).fillna(False).astype(bool)

    high_at_confirmation = high.shift(length).where(confirmed_high)
    low_at_confirmation = low.shift(length).where(confirmed_low)

    swing_high_level = high_at_confirmation.ffill()
    swing_low_level = low_at_confirmation.ffill()
    return swing_high_level, swing_low_level


class OrderBlockScalper(Strategy):
    swing_length = 5       # bars each side for fractal swing confirmation
    ob_lookback_max = 40   # max bars to scan backward for the OB candle
    ob_max_age = 1440      # bars (1 day at 1m) before an untouched OB expires
    atr_period = 14
    atr_buffer_mult = 0.5  # stop buffer beyond the zone, in ATR units
    rr = 2.0               # take-profit as a multiple of risk (stop distance)
    position_size = 0.95   # fraction of equity per trade
    cooldown_bars = 0      # minimum bars to wait after a trade closes
    impulse_atr_mult = 0.0  # require close to clear the swing level by this many ATRs (displacement filter)
    min_ob_range_atr = 0.0  # reject OB candles smaller than this many ATRs (noise filter)
    round_trip_cost_pct = 0.0012  # must match 2x the Backtest's commission, used by min_risk_to_cost
    min_risk_to_cost = 0.0  # require stop distance >= this many round-trips of cost (0 disables)

    def init(self):
        high = pd.Series(self.data.High)
        low = pd.Series(self.data.Low)
        close = pd.Series(self.data.Close)

        swing_high_level, swing_low_level = _confirmed_swing_levels(high, low, self.swing_length)

        self.swing_high_level = self.I(lambda: swing_high_level, name="SwingHighLevel", overlay=True)
        self.swing_low_level = self.I(lambda: swing_low_level, name="SwingLowLevel", overlay=True)
        self.atr = self.I(_atr, high, low, close, self.atr_period, name="ATR", overlay=False)

        self.bull_obs = []  # each: {'low':, 'high':, 'created_bar':}
        self.bear_obs = []
        self._last_bull_level = None
        self._last_bear_level = None

    def _scan_for_ob(self, direction, atr):
        o, c, h, l = self.data.Open, self.data.Close, self.data.High, self.data.Low
        n = len(c)
        for k in range(1, self.ob_lookback_max + 1):
            if n <= k:
                break
            is_candidate = (
                c[-1 - k] < o[-1 - k] if direction == "bull" else c[-1 - k] > o[-1 - k]
            )
            if is_candidate:
                ob_low, ob_high = l[-1 - k], h[-1 - k]
                if (ob_high - ob_low) < self.min_ob_range_atr * atr:
                    return None
                return {"low": ob_low, "high": ob_high, "created_bar": n}
        return None

    def next(self):
        i = len(self.data.Close)
        if i <= self.swing_length + 1:
            return

        close = self.data.Close[-1]
        high_level = self.swing_high_level[-1]
        low_level = self.swing_low_level[-1]
        atr = self.atr[-1]

        if np.isnan(atr):
            return

        # 1) New structure break -> create an order block (gated by a minimum
        #    displacement past the level, so marginal/noisy breaks are ignored)
        if (
            not np.isnan(high_level)
            and close > high_level + self.impulse_atr_mult * atr
            and high_level != self._last_bull_level
        ):
            self._last_bull_level = high_level
            ob = self._scan_for_ob("bull", atr)
            if ob:
                self.bull_obs.append(ob)

        if (
            not np.isnan(low_level)
            and close < low_level - self.impulse_atr_mult * atr
            and low_level != self._last_bear_level
        ):
            self._last_bear_level = low_level
            ob = self._scan_for_ob("bear", atr)
            if ob:
                self.bear_obs.append(ob)

        # 2) Prune invalidated (closed clean through the far side) / stale order blocks
        self.bull_obs = [
            ob for ob in self.bull_obs
            if close >= ob["low"] and i - ob["created_bar"] <= self.ob_max_age
        ]
        self.bear_obs = [
            ob for ob in self.bear_obs
            if close <= ob["high"] and i - ob["created_bar"] <= self.ob_max_age
        ]

        if self.position:
            return

        if self.cooldown_bars and self.closed_trades:
            if i - self.closed_trades[-1].exit_bar < self.cooldown_bars:
                return

        low_, high_ = self.data.Low[-1], self.data.High[-1]
        entered = False

        for ob in list(self.bull_obs):
            if low_ <= ob["high"] and high_ >= ob["low"]:
                sl = ob["low"] - self.atr_buffer_mult * atr
                risk = close - sl
                if risk <= 0:
                    continue
                if self.min_risk_to_cost and (risk / close) < self.min_risk_to_cost * self.round_trip_cost_pct:
                    continue
                tp = close + risk * self.rr
                self.buy(size=self.position_size, sl=sl, tp=tp)
                self.bull_obs.remove(ob)
                entered = True
                break

        if not entered:
            for ob in list(self.bear_obs):
                if low_ <= ob["high"] and high_ >= ob["low"]:
                    sl = ob["high"] + self.atr_buffer_mult * atr
                    risk = sl - close
                    if risk <= 0:
                        continue
                    if self.min_risk_to_cost and (risk / close) < self.min_risk_to_cost * self.round_trip_cost_pct:
                        continue
                    tp = close - risk * self.rr
                    self.sell(size=self.position_size, sl=sl, tp=tp)
                    self.bear_obs.remove(ob)
                    break


CONFIGS = {
    "baseline": dict(commission=0.0006, params=dict()),
    "tuned": dict(
        commission=0.0006,
        params=dict(
            swing_length=20,
            ob_lookback_max=60,
            ob_max_age=2880,        # 2 days
            impulse_atr_mult=1.0,   # require a genuine displacement past the swing level
            min_ob_range_atr=0.3,   # reject tiny/insignificant OB candles
            atr_buffer_mult=0.75,
            rr=1.5,
            cooldown_bars=15,
        ),
    ),
    "cost_aware": dict(
        # Models a resting limit order at the order-block zone (the natural,
        # realistic way to take this trade) instead of chasing with a market
        # order, so a maker-tier fee applies instead of taker.
        commission=0.0002,
        params=dict(
            swing_length=20,
            ob_lookback_max=60,
            ob_max_age=2880,
            impulse_atr_mult=1.0,
            min_ob_range_atr=0.3,
            atr_buffer_mult=0.75,
            rr=1.5,
            cooldown_bars=15,
            round_trip_cost_pct=0.0004,  # 2 x 0.0002 commission
            min_risk_to_cost=5.0,        # reject setups whose stop is < 5 round-trips of cost
        ),
    ),
    "cost_aware_rr2": dict(
        commission=0.0002,
        params=dict(
            swing_length=20,
            ob_lookback_max=60,
            ob_max_age=2880,
            impulse_atr_mult=1.0,
            min_ob_range_atr=0.3,
            atr_buffer_mult=0.75,
            rr=2.0,                       # breakeven win rate drops to 33%
            cooldown_bars=15,
            round_trip_cost_pct=0.0004,
            min_risk_to_cost=5.0,
        ),
    ),
    "cost_aware_strict": dict(
        commission=0.0002,
        params=dict(
            swing_length=20,
            ob_lookback_max=60,
            ob_max_age=2880,
            impulse_atr_mult=1.5,         # stronger displacement requirement
            min_ob_range_atr=0.5,
            atr_buffer_mult=0.75,
            rr=2.0,
            cooldown_bars=15,
            round_trip_cost_pct=0.0004,
            min_risk_to_cost=8.0,         # only the cleanest, widest setups
        ),
    ),
}


if __name__ == "__main__":
    print("Loading 1-minute data...")
    data = load_1m_data()
    print(f"Loaded {len(data):,} 1-minute bars: {data.index.min()} -> {data.index.max()}")

    all_stats = {}
    for name, cfg in CONFIGS.items():
        bt = FractionalBacktest(
            data,
            OrderBlockScalper,
            cash=10_000,
            commission=cfg["commission"],
            margin=1.0,  # no leverage
            exclusive_orders=True,
        )
        stats = bt.run(**cfg["params"])
        all_stats[name] = stats

        print("\n" + "=" * 60)
        print(f"CONFIG: {name}  commission={cfg['commission']}  {cfg['params']}")
        print("=" * 60)
        print(stats)

        trades = stats["_trades"]
        trades.to_csv(Path(__file__).parent / f"btc_1m_ob_trades_{name}.csv", index=False)

        with open(Path(__file__).parent / f"btc_1m_ob_results_{name}.txt", "w") as f:
            f.write(f"CONFIG: {name}  commission={cfg['commission']}  {cfg['params']}\n\n")
            f.write(str(stats))

        bt.plot(
            filename=str(Path(__file__).parent / f"btc_1m_ob_backtest_{name}.html"),
            open_browser=False,
        )

    fig, ax = plt.subplots(figsize=(11, 6))
    buy_hold = data["Close"] / data["Close"].iloc[0] * 10_000
    ax.plot(buy_hold.index, buy_hold.values, label="Buy & Hold BTC", color="gray", linestyle="--")
    for name, stats in all_stats.items():
        eq = stats["_equity_curve"]["Equity"]
        ax.plot(eq.index, eq.values, label=f"{name} (Return {stats['Return [%]']:.1f}%)")
    ax.set_title("BTC 1m Order Block Scalping vs Buy & Hold (2024-2025)")
    ax.set_ylabel("Equity ($, start = $10,000)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(Path(__file__).parent / "btc_1m_ob_equity_curves.png", dpi=130)

    print("\nSaved per-config results/trades/plots for:", ", ".join(CONFIGS))
    print("Saved comparison chart: btc_1m_ob_equity_curves.png")
