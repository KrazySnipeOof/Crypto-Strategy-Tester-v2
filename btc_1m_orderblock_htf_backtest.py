"""
BTC/USDT order-block scalping backtest, v2: higher-timeframe (HTF) structure,
1-minute entries.

This is the standard ICT/SMC approach -- "HTF for bias/structure, LTF for
entry" -- and a direct response to what the single-timeframe version
(btc_1m_orderblock_scalping_backtest.py) found: order blocks built from raw
1-minute swings are too noisy to carry real predictive edge, and tightening
filters only ever approached breakeven, never crossed it. Deriving the swing
structure and order-block candle from a higher timeframe (15m / 1h) should
produce far fewer, cleaner, more significant zones, while still entering with
1-minute precision (tight stop, exact retracement fill) to keep costs low.

Mechanics:
  - Resample 1m bars up to the HTF (e.g. 15min / 1h).
  - Detect confirmed swing highs/lows on the HTF series (same lagged-fractal
    method as before, lag = htf_swing_length HTF bars).
  - On each HTF bar whose Close breaks a confirmed swing level by more than
    `impulse_atr_mult` HTF-ATR, scan backward on HTF bars for the order-block
    candle (last opposite-colour HTF candle) and record its [Low, High] zone.
  - That zone becomes "live" starting at the HTF bar's *close* time -- i.e.
    the first 1-minute bar at or after that timestamp -- so there is no
    lookahead: nothing about the zone is used before it could really be known.
  - From there, mitigation/invalidation/expiry and entries all happen on the
    1-minute series, identical in spirit to the single-timeframe version: a
    retracement into an unmitigated zone triggers an entry in the breakout
    direction, stop just beyond the zone (buffered by 1-minute ATR), target a
    fixed risk multiple.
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
    """Local fix for numpy 2.x read-only array bug, see other scripts in this repo."""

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
    window = 2 * length + 1
    raw_high = high == high.rolling(window, center=True).max()
    raw_low = low == low.rolling(window, center=True).min()

    confirmed_high = raw_high.shift(length).fillna(False).astype(bool)
    confirmed_low = raw_low.shift(length).fillna(False).astype(bool)

    high_at_confirmation = high.shift(length).where(confirmed_high)
    low_at_confirmation = low.shift(length).where(confirmed_low)

    return high_at_confirmation.ffill(), low_at_confirmation.ffill()


def _resample_htf(open_1m, high_1m, low_1m, close_1m, rule):
    o = open_1m.resample(rule).first()
    h = high_1m.resample(rule).max()
    l = low_1m.resample(rule).min()
    c = close_1m.resample(rule).last()
    return pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c}).dropna()


def _htf_order_block_events(
    htf, swing_length, ob_lookback_max, impulse_atr_mult, min_ob_range_atr,
    atr_period, htf_rule,
):
    """
    Scan HTF bars for confirmed structure breaks and the order-block candle
    that preceded each one. Returns a list of dicts:
      {'time': <first 1m timestamp this zone is tradeable from>,
       'direction': 'bull'|'bear', 'low':, 'high':}
    `time` is the HTF bar's own close time -- everything used to create the
    event (its Close, the swing level, ATR) is only known once that bar has
    actually closed, so this is lookahead-safe by construction.
    """
    high, low, close, open_ = htf["High"], htf["Low"], htf["Close"], htf["Open"]
    swing_high_level, swing_low_level = _confirmed_swing_levels(high, low, swing_length)
    atr = _atr(high, low, close, atr_period)
    htf_delta = pd.Timedelta(htf_rule)

    o_arr, c_arr, h_arr, l_arr = open_.values, close.values, high.values, low.values
    shl, sll, atr_arr = swing_high_level.values, swing_low_level.values, atr.values

    events = []
    last_bull_level = None
    last_bear_level = None
    n = len(htf)

    for i in range(n):
        a = atr_arr[i]
        if np.isnan(a):
            continue
        cl = c_arr[i]
        hl, ll = shl[i], sll[i]
        confirmed_time = htf.index[i] + htf_delta

        if not np.isnan(hl) and cl > hl + impulse_atr_mult * a and hl != last_bull_level:
            last_bull_level = hl
            for k in range(1, ob_lookback_max + 1):
                if i - k < 0:
                    break
                if c_arr[i - k] < o_arr[i - k]:
                    ob_low, ob_high = l_arr[i - k], h_arr[i - k]
                    if (ob_high - ob_low) >= min_ob_range_atr * a:
                        events.append({"time": confirmed_time, "direction": "bull",
                                        "low": ob_low, "high": ob_high})
                    break

        if not np.isnan(ll) and cl < ll - impulse_atr_mult * a and ll != last_bear_level:
            last_bear_level = ll
            for k in range(1, ob_lookback_max + 1):
                if i - k < 0:
                    break
                if c_arr[i - k] > o_arr[i - k]:
                    ob_low, ob_high = l_arr[i - k], h_arr[i - k]
                    if (ob_high - ob_low) >= min_ob_range_atr * a:
                        events.append({"time": confirmed_time, "direction": "bear",
                                        "low": ob_low, "high": ob_high})
                    break

    return events


def _events_to_1m_arrays(events, index):
    new_bull_low = pd.Series(np.nan, index=index)
    new_bull_high = pd.Series(np.nan, index=index)
    new_bear_low = pd.Series(np.nan, index=index)
    new_bear_high = pd.Series(np.nan, index=index)
    n = len(index)

    for e in events:
        pos = index.searchsorted(e["time"])
        if pos >= n:
            continue
        t = index[pos]
        if e["direction"] == "bull":
            new_bull_low.loc[t] = e["low"]
            new_bull_high.loc[t] = e["high"]
        else:
            new_bear_low.loc[t] = e["low"]
            new_bear_high.loc[t] = e["high"]

    return new_bull_low.values, new_bull_high.values, new_bear_low.values, new_bear_high.values


class OrderBlockScalperHTF(Strategy):
    htf_rule = "15min"
    htf_swing_length = 3      # HTF bars each side for fractal swing confirmation
    htf_atr_period = 14
    ob_lookback_max = 20      # max HTF bars to scan backward for the OB candle
    ob_max_age = 2880         # 1m bars before an untouched OB expires
    atr_period = 14           # 1-minute ATR, used for the entry stop buffer
    atr_buffer_mult = 0.75
    rr = 1.5
    position_size = 0.95
    cooldown_bars = 0
    impulse_atr_mult = 1.0
    min_ob_range_atr = 0.3
    round_trip_cost_pct = 0.0012
    min_risk_to_cost = 0.0

    def init(self):
        idx = self.data.index
        open_1m = pd.Series(self.data.Open, index=idx)
        high_1m = pd.Series(self.data.High, index=idx)
        low_1m = pd.Series(self.data.Low, index=idx)
        close_1m = pd.Series(self.data.Close, index=idx)

        htf = _resample_htf(open_1m, high_1m, low_1m, close_1m, self.htf_rule)
        events = _htf_order_block_events(
            htf, self.htf_swing_length, self.ob_lookback_max,
            self.impulse_atr_mult, self.min_ob_range_atr, self.htf_atr_period,
            self.htf_rule,
        )
        new_bull_low, new_bull_high, new_bear_low, new_bear_high = _events_to_1m_arrays(events, idx)

        self.atr = self.I(_atr, high_1m, low_1m, close_1m, self.atr_period, name="ATR_1m", overlay=False)
        self.new_bull_low = self.I(lambda: new_bull_low, name="NewBullLow", overlay=False)
        self.new_bull_high = self.I(lambda: new_bull_high, name="NewBullHigh", overlay=False)
        self.new_bear_low = self.I(lambda: new_bear_low, name="NewBearLow", overlay=False)
        self.new_bear_high = self.I(lambda: new_bear_high, name="NewBearHigh", overlay=False)

        self.bull_obs = []  # each: {'low':, 'high':, 'created_bar':}
        self.bear_obs = []

    def next(self):
        i = len(self.data.Close)
        atr = self.atr[-1]
        if np.isnan(atr):
            return

        close = self.data.Close[-1]

        if not np.isnan(self.new_bull_low[-1]):
            self.bull_obs.append({"low": self.new_bull_low[-1], "high": self.new_bull_high[-1], "created_bar": i})
        if not np.isnan(self.new_bear_low[-1]):
            self.bear_obs.append({"low": self.new_bear_low[-1], "high": self.new_bear_high[-1], "created_bar": i})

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
    "htf15_cost_aware": dict(
        commission=0.0002,
        params=dict(
            htf_rule="15min", htf_swing_length=3, ob_lookback_max=20, ob_max_age=2880,
            impulse_atr_mult=1.0, min_ob_range_atr=0.3, atr_buffer_mult=0.75,
            rr=1.5, cooldown_bars=15, round_trip_cost_pct=0.0004, min_risk_to_cost=5.0,
        ),
    ),
    "htf15_strict": dict(
        commission=0.0002,
        params=dict(
            htf_rule="15min", htf_swing_length=3, ob_lookback_max=20, ob_max_age=2880,
            impulse_atr_mult=1.5, min_ob_range_atr=0.5, atr_buffer_mult=0.75,
            rr=2.0, cooldown_bars=15, round_trip_cost_pct=0.0004, min_risk_to_cost=8.0,
        ),
    ),
    "htf1h_cost_aware": dict(
        commission=0.0002,
        params=dict(
            htf_rule="1h", htf_swing_length=2, ob_lookback_max=15, ob_max_age=4320,
            impulse_atr_mult=1.0, min_ob_range_atr=0.3, atr_buffer_mult=0.75,
            rr=1.5, cooldown_bars=15, round_trip_cost_pct=0.0004, min_risk_to_cost=5.0,
        ),
    ),
    "htf1h_strict": dict(
        commission=0.0002,
        params=dict(
            htf_rule="1h", htf_swing_length=2, ob_lookback_max=15, ob_max_age=4320,
            impulse_atr_mult=1.5, min_ob_range_atr=0.5, atr_buffer_mult=0.75,
            rr=2.0, cooldown_bars=15, round_trip_cost_pct=0.0004, min_risk_to_cost=8.0,
        ),
    ),
    # htf1h_cost_aware nudged toward the smooth, monotonically-improving
    # direction found by a one-at-a-time parameter sensitivity sweep on BTC
    # ALONE (see btc_1m_obhtf_sensitivity.py). Looked robust in BTC's own
    # parameter neighborhood -- but re-tested unchanged on ETH, it
    # underperformed plain htf1h_cost_aware (lower return AND lower Sharpe on
    # ETH). That gap is the tell: this config was overfit to BTC's specific
    # 2024-2025 sample, not a generalizable improvement. Kept here only as a
    # documented negative result; htf1h_joint_robust below supersedes it.
    "htf1h_robust": dict(
        commission=0.0002,
        params=dict(
            htf_rule="1h", htf_swing_length=2, ob_lookback_max=15, ob_max_age=4320,
            impulse_atr_mult=1.0, min_ob_range_atr=0.3, atr_buffer_mult=0.75,
            rr=2.0, cooldown_bars=60, round_trip_cost_pct=0.0004, min_risk_to_cost=10.0,
        ),
    ),
    # Redo of the sensitivity sweep (see btc_eth_joint_sensitivity.py), this
    # time scoring every candidate on BOTH BTC and ETH and keeping only
    # changes that improved (or didn't hurt) both -- a minimax criterion
    # instead of single-asset curve-fitting. Only cooldown_bars and
    # min_risk_to_cost passed that bar; rr=2.0 (htf1h_robust's change) was
    # rejected here because it explicitly traded ETH performance away for
    # BTC's. This is the config that should actually be trusted most.
    "htf1h_joint_robust": dict(
        commission=0.0002,
        params=dict(
            htf_rule="1h", htf_swing_length=2, ob_lookback_max=15, ob_max_age=4320,
            impulse_atr_mult=1.0, min_ob_range_atr=0.3, atr_buffer_mult=0.75,
            rr=1.5, cooldown_bars=0, round_trip_cost_pct=0.0004, min_risk_to_cost=7.0,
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
            OrderBlockScalperHTF,
            cash=10_000,
            commission=cfg["commission"],
            margin=1.0,
            exclusive_orders=True,
        )
        stats = bt.run(**cfg["params"])
        all_stats[name] = stats

        print("\n" + "=" * 60)
        print(f"CONFIG: {name}  commission={cfg['commission']}  {cfg['params']}")
        print("=" * 60)
        print(stats)

        trades = stats["_trades"]
        trades.to_csv(Path(__file__).parent / f"btc_1m_obhtf_trades_{name}.csv", index=False)

        with open(Path(__file__).parent / f"btc_1m_obhtf_results_{name}.txt", "w") as f:
            f.write(f"CONFIG: {name}  commission={cfg['commission']}  {cfg['params']}\n\n")
            f.write(str(stats))

        bt.plot(
            filename=str(Path(__file__).parent / f"btc_1m_obhtf_backtest_{name}.html"),
            open_browser=False,
        )

    fig, ax = plt.subplots(figsize=(11, 6))
    buy_hold = data["Close"] / data["Close"].iloc[0] * 10_000
    ax.plot(buy_hold.index, buy_hold.values, label="Buy & Hold BTC", color="gray", linestyle="--")
    for name, stats in all_stats.items():
        eq = stats["_equity_curve"]["Equity"]
        ax.plot(eq.index, eq.values, label=f"{name} (Return {stats['Return [%]']:.1f}%)")
    ax.set_title("BTC HTF-structure / 1m-entry Order Blocks vs Buy & Hold (2024-2025)")
    ax.set_ylabel("Equity ($, start = $10,000)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(Path(__file__).parent / "btc_1m_obhtf_equity_curves.png", dpi=130)

    print("\nSaved per-config results/trades/plots for:", ", ".join(CONFIGS))
    print("Saved comparison chart: btc_1m_obhtf_equity_curves.png")
