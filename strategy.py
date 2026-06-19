"""
Backtesting Strategy Module
Defines trading strategies for backtesting.py
"""

from backtesting import Strategy
from backtesting.lib import crossover
import pandas as pd
import numpy as np


class SimpleMovingAverageStrategy(Strategy):
    """
    Simple Moving Average Crossover Strategy
    
    Buys when fast MA crosses above slow MA
    Sells when fast MA crosses below slow MA
    """
    
    # Strategy parameters (can be optimized)
    fast_period = 10
    slow_period = 30
    
    def init(self):
        """Initialize indicators"""
        # Calculate moving averages using pandas rolling
        def sma(data, period):
            return pd.Series(data).rolling(period).mean()
        
        self.fast_ma = self.I(sma, self.data.Close, self.fast_period)
        self.slow_ma = self.I(sma, self.data.Close, self.slow_period)
    
    def next(self):
        """Trading logic executed on each bar"""
        # Buy signal: fast MA crosses above slow MA
        if crossover(self.fast_ma, self.slow_ma):
            if not self.position:
                self.buy()
        
        # Sell signal: fast MA crosses below slow MA
        elif crossover(self.slow_ma, self.fast_ma):
            if self.position:
                self.sell()


class RSIStrategy(Strategy):
    """
    RSI-based Strategy
    
    Buys when RSI oversold (< 30)
    Sells when RSI overbought (> 70)
    """
    
    rsi_period = 14
    rsi_oversold = 30
    rsi_overbought = 70
    
    def init(self):
        """Initialize indicators"""
        # Calculate RSI using pandas
        def rsi(data, period):
            series = pd.Series(data)
            delta = series.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            return 100 - (100 / (1 + rs))
        
        self.rsi = self.I(rsi, self.data.Close, self.rsi_period)
    
    def next(self):
        """Trading logic"""
        # Buy when RSI is oversold
        if self.rsi < self.rsi_oversold:
            if not self.position:
                self.buy()
        
        # Sell when RSI is overbought
        elif self.rsi > self.rsi_overbought:
            if self.position:
                self.sell()


class TrendFollowingStrategy(Strategy):
    """
    Trend Following Strategy using EMA and RSI
    
    Uses EMA crossover for trend direction
    Uses RSI for entry confirmation
    """
    
    ema_fast = 12
    ema_slow = 26
    rsi_period = 14
    rsi_threshold = 50
    
    def init(self):
        """Initialize indicators"""
        # Calculate EMA using pandas
        def ema(data, period):
            return pd.Series(data).ewm(span=period, adjust=False).mean()
        
        # Calculate RSI using pandas
        def rsi(data, period):
            series = pd.Series(data)
            delta = series.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            return 100 - (100 / (1 + rs))
        
        self.ema_fast = self.I(ema, self.data.Close, self.ema_fast)
        self.ema_slow = self.I(ema, self.data.Close, self.ema_slow)
        self.rsi = self.I(rsi, self.data.Close, self.rsi_period)
    
    def next(self):
        """Trading logic"""
        # Buy: Fast EMA above slow EMA (uptrend) and RSI > threshold
        if crossover(self.ema_fast, self.ema_slow) and self.rsi > self.rsi_threshold:
            if not self.position:
                self.buy()
        
        # Sell: Fast EMA crosses below slow EMA (downtrend)
        elif crossover(self.ema_slow, self.ema_fast):
            if self.position:
                self.sell()


# Default strategy to use
DefaultStrategy = SimpleMovingAverageStrategy

