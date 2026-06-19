"""
Tick Data to OHLCV Converter
Converts tick-by-tick CSV data into OHLCV candles for multiple timeframes
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
from datetime import datetime


def load_tick_csv(
    file_path: str,
    timestamp_col: str = 'timestamp',
    price_col: str = 'price',
    volume_col: str = 'volume',
    timestamp_format: Optional[str] = None
) -> pd.DataFrame:
    """
    Load tick CSV data into pandas DataFrame.
    
    Args:
        file_path: Path to CSV file
        timestamp_col: Name of timestamp column
        price_col: Name of price column
        volume_col: Name of volume column
        timestamp_format: Optional format string for parsing timestamps
                         (e.g., '%Y-%m-%d %H:%M:%S' or None for auto-detect)
    
    Returns:
        DataFrame with DatetimeIndex and columns [price, volume]
    """
    try:
        df = pd.read_csv(file_path)
        
        # Validate required columns exist
        required_cols = [timestamp_col, price_col, volume_col]
        missing = [col for col in required_cols if col not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        
        # Convert timestamp to datetime
        if timestamp_format:
            df[timestamp_col] = pd.to_datetime(df[timestamp_col], format=timestamp_format)
        else:
            # Try auto-detection
            df[timestamp_col] = pd.to_datetime(df[timestamp_col], errors='coerce')
        
        # Remove rows with invalid timestamps
        df = df.dropna(subset=[timestamp_col])
        
        # Set timestamp as index
        df = df.set_index(timestamp_col).sort_index()
        
        # Select and rename columns
        df = df[[price_col, volume_col]].rename(columns={price_col: 'price', volume_col: 'volume'})
        
        # Ensure numeric types
        df['price'] = pd.to_numeric(df['price'], errors='coerce')
        df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
        
        # Remove rows with invalid prices
        df = df.dropna(subset=['price'])
        
        print(f"Loaded {len(df)} tick records from {df.index.min()} to {df.index.max()}")
        
        return df
        
    except Exception as e:
        print(f"Error loading tick CSV: {e}")
        raise


def ticks_to_ohlcv(
    tick_df: pd.DataFrame,
    timeframe: str = '1min'
) -> pd.DataFrame:
    """
    Convert tick data to OHLCV candles using pandas resample.
    
    This follows professional best practices for tick-to-OHLCV conversion:
    - Open: First price in the period
    - High: Maximum price in the period
    - Low: Minimum price in the period
    - Close: Last price in the period
    - Volume: Sum of volumes in the period
    
    Args:
        tick_df: DataFrame with DatetimeIndex and columns ['price', 'volume']
        timeframe: Pandas offset string (e.g., '1min', '5min', '15min', '1H', '4H', '1D')
    
    Returns:
        DataFrame with DatetimeIndex and columns ['open', 'high', 'low', 'close', 'volume']
    """
    if tick_df.empty:
        return pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume'])
    
    # Resample to create OHLCV candles
    ohlcv = pd.DataFrame()
    
    # Open: first price in each period
    ohlcv['open'] = tick_df['price'].resample(timeframe).first()
    
    # High: maximum price in each period
    ohlcv['high'] = tick_df['price'].resample(timeframe).max()
    
    # Low: minimum price in each period
    ohlcv['low'] = tick_df['price'].resample(timeframe).min()
    
    # Close: last price in each period
    ohlcv['close'] = tick_df['price'].resample(timeframe).last()
    
    # Volume: sum of volumes in each period
    ohlcv['volume'] = tick_df['volume'].resample(timeframe).sum()
    
    # Remove rows with NaN (periods with no ticks)
    ohlcv = ohlcv.dropna()
    
    return ohlcv


def convert_ohlcv_to_multiple_timeframes(
    tick_df: pd.DataFrame,
    timeframes: list = ['1min', '5min', '15min', '1H', '4H', '1D']
) -> Dict[str, pd.DataFrame]:
    """
    Convert tick data to OHLCV for multiple timeframes.
    
    Args:
        tick_df: DataFrame with DatetimeIndex and columns ['price', 'volume']
        timeframes: List of pandas offset strings
    
    Returns:
        Dictionary mapping timeframe strings to OHLCV DataFrames
    """
    result = {}
    
    for tf in timeframes:
        ohlcv = ticks_to_ohlcv(tick_df, tf)
        if not ohlcv.empty:
            result[tf] = ohlcv
            print(f"  {tf}: {len(ohlcv)} candles")
        else:
            print(f"  {tf}: No data")
    
    return result


def ohlcv_to_json_format(ohlcv_df: pd.DataFrame) -> list:
    """
    Convert OHLCV DataFrame to JSON format suitable for charting libraries.
    
    Args:
        ohlcv_df: DataFrame with DatetimeIndex and OHLCV columns
    
    Returns:
        List of dictionaries with 'time' (Unix timestamp) and OHLCV values
    """
    if ohlcv_df.empty:
        return []
    
    # Convert DatetimeIndex to Unix timestamps
    timestamps = (ohlcv_df.index.astype(np.int64) // 10**9).astype(int)
    
    result = []
    for idx, (ts, row) in enumerate(zip(timestamps, ohlcv_df.itertuples())):
        result.append({
            'time': ts,
            'open': float(row.open),
            'high': float(row.high),
            'low': float(row.low),
            'close': float(row.close),
            'volume': float(row.volume)
        })
    
    return result


# Timeframe mapping for user-friendly names
TIMEFRAME_MAP = {
    '1m': '1min',
    '5m': '5min',
    '15m': '15min',
    '1H': '1H',
    '4H': '4H',
    '1D': '1D'
}


if __name__ == "__main__":
    # Example usage
    print("Tick to OHLCV Converter")
    print("=" * 60)
    
    # Example: Create sample tick data
    dates = pd.date_range('2024-01-01', periods=10000, freq='1S')
    np.random.seed(42)
    prices = 50000 + np.cumsum(np.random.randn(10000) * 10)
    volumes = np.random.uniform(0.1, 10, 10000)
    
    tick_df = pd.DataFrame({
        'price': prices,
        'volume': volumes
    }, index=dates)
    
    print(f"\nSample tick data: {len(tick_df)} ticks")
    print(tick_df.head())
    
    # Convert to multiple timeframes
    print("\nConverting to OHLCV timeframes...")
    ohlcv_dict = convert_ohlcv_to_multiple_timeframes(tick_df)
    
    print("\nSample 1-minute OHLCV:")
    print(ohlcv_dict['1min'].head(10))
    
    print("\nSample 1-hour OHLCV:")
    print(ohlcv_dict['1H'].head(10))


