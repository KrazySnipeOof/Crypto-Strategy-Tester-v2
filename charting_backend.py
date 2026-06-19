"""
FastAPI Backend for TradingView-style Charting Tool
Serves OHLCV data for multiple timeframes and symbols
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Optional, Dict, List
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import glob
from tick_to_ohlcv import (
    load_tick_csv, 
    convert_ohlcv_to_multiple_timeframes,
    ohlcv_to_json_format,
    TIMEFRAME_MAP
)
import load_data  # For existing OHLCV data

app = FastAPI(title="TradingView-Style Charting API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory cache for OHLCV data
ohlcv_cache: Dict[str, Dict[str, pd.DataFrame]] = {}


def load_existing_ohlcv_data(symbol: str) -> Optional[pd.DataFrame]:
    """
    Load existing minute-level OHLCV data from the crypto csv data directory.
    This is a fallback if tick data is not available.
    """
    try:
        df = load_data.load_symbol_data(symbol)
        if df is not None and len(df) > 0:
            # Ensure column names are lowercase
            df.columns = [col.lower() for col in df.columns]
            return df
        return None
    except Exception as e:
        print(f"Error loading existing data for {symbol}: {e}")
        return None


def resample_ohlcv_to_timeframe(
    ohlcv_df: pd.DataFrame,
    timeframe: str
) -> pd.DataFrame:
    """
    Resample existing OHLCV data to a different timeframe.
    
    Args:
        ohlcv_df: DataFrame with OHLCV columns
        timeframe: Target timeframe (e.g., '5min', '15min', '1H', '4H', '1D')
    
    Returns:
        Resampled OHLCV DataFrame
    """
    if ohlcv_df.empty:
        return pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume'])
    
    # Ensure index is DatetimeIndex
    if not isinstance(ohlcv_df.index, pd.DatetimeIndex):
        raise ValueError("DataFrame index must be DatetimeIndex")
    
    # Resample OHLCV data
    resampled = pd.DataFrame()
    resampled['open'] = ohlcv_df['open'].resample(timeframe).first()
    resampled['high'] = ohlcv_df['high'].resample(timeframe).max()
    resampled['low'] = ohlcv_df['low'].resample(timeframe).min()
    resampled['close'] = ohlcv_df['close'].resample(timeframe).last()
    resampled['volume'] = ohlcv_df['volume'].resample(timeframe).sum()
    
    # Remove NaN rows
    resampled = resampled.dropna()
    
    return resampled


def get_ohlcv_data(
    symbol: str,
    timeframe: str = '1min',
    use_tick_data: bool = False,
    tick_csv_path: Optional[str] = None
) -> pd.DataFrame:
    """
    Get OHLCV data for a symbol and timeframe.
    Tries tick data first, then falls back to existing OHLCV data.
    
    Args:
        symbol: Symbol name (e.g., 'BTC', 'ETH')
        timeframe: Timeframe string (e.g., '1min', '5min', '1H')
        use_tick_data: Whether to use tick CSV data
        tick_csv_path: Path to tick CSV file (if using tick data)
    
    Returns:
        OHLCV DataFrame
    """
    cache_key = f"{symbol}_{timeframe}"
    
    # Check cache first
    if symbol in ohlcv_cache and timeframe in ohlcv_cache[symbol]:
        return ohlcv_cache[symbol][timeframe]
    
    # Try loading tick data if specified
    if use_tick_data and tick_csv_path and os.path.exists(tick_csv_path):
        try:
            print(f"Loading tick data from {tick_csv_path}...")
            tick_df = load_tick_csv(tick_csv_path)
            ohlcv_dict = convert_ohlcv_to_multiple_timeframes(tick_df)
            
            if timeframe in ohlcv_dict:
                # Cache the result
                if symbol not in ohlcv_cache:
                    ohlcv_cache[symbol] = {}
                ohlcv_cache[symbol][timeframe] = ohlcv_dict[timeframe]
                return ohlcv_dict[timeframe]
        except Exception as e:
            print(f"Error loading tick data: {e}")
    
    # Fallback to existing OHLCV data
    print(f"Loading existing OHLCV data for {symbol}...")
    base_df = load_existing_ohlcv_data(symbol)
    
    if base_df is None or base_df.empty:
        raise ValueError(f"No data available for symbol {symbol}")
    
    # If requesting 1-minute data, return as-is
    if timeframe == '1min':
        if symbol not in ohlcv_cache:
            ohlcv_cache[symbol] = {}
        ohlcv_cache[symbol][timeframe] = base_df
        return base_df
    
    # Resample to requested timeframe
    resampled = resample_ohlcv_to_timeframe(base_df, timeframe)
    
    # Cache the result
    if symbol not in ohlcv_cache:
        ohlcv_cache[symbol] = {}
    ohlcv_cache[symbol][timeframe] = resampled
    
    return resampled


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "TradingView-Style Charting API",
        "endpoints": {
            "/candles": "Get OHLCV candles",
            "/timeframes": "Get available timeframes",
            "/symbols": "Get available symbols"
        }
    }


@app.get("/candles")
async def get_candles(
    symbol: str = Query(..., description="Symbol name (e.g., BTC, ETH)"),
    tf: str = Query("1m", description="Timeframe (1m, 5m, 15m, 1H, 4H, 1D)"),
    start: Optional[int] = Query(None, description="Start timestamp (Unix seconds)"),
    end: Optional[int] = Query(None, description="End timestamp (Unix seconds)"),
    limit: int = Query(5000, description="Maximum number of candles to return")
):
    """
    Get OHLCV candles for a symbol and timeframe.
    
    Returns JSON in format suitable for TradingView Lightweight Charts:
    [
        {
            "time": 1609459200,  // Unix timestamp
            "open": 29000.0,
            "high": 29500.0,
            "low": 28800.0,
            "close": 29300.0,
            "volume": 1234.56
        },
        ...
    ]
    """
    try:
        # Convert user-friendly timeframe to pandas format
        tf_pandas = TIMEFRAME_MAP.get(tf, tf)
        
        # Get OHLCV data
        ohlcv_df = get_ohlcv_data(symbol, tf_pandas)
        
        if ohlcv_df.empty:
            return JSONResponse(
                status_code=404,
                content={"error": f"No data available for {symbol} at timeframe {tf}"}
            )
        
        # Apply time range filter if provided
        if start is not None:
            start_dt = pd.Timestamp.fromtimestamp(start, tz='UTC')
            ohlcv_df = ohlcv_df[ohlcv_df.index >= start_dt]
        
        if end is not None:
            end_dt = pd.Timestamp.fromtimestamp(end, tz='UTC')
            ohlcv_df = ohlcv_df[ohlcv_df.index <= end_dt]
        
        # Limit number of candles
        if len(ohlcv_df) > limit:
            ohlcv_df = ohlcv_df.tail(limit)
        
        # Convert to JSON format
        candles = ohlcv_to_json_format(ohlcv_df)
        
        return {
            "symbol": symbol,
            "timeframe": tf,
            "candles": candles,
            "count": len(candles),
            "start_time": int(ohlcv_df.index.min().timestamp()) if not ohlcv_df.empty else None,
            "end_time": int(ohlcv_df.index.max().timestamp()) if not ohlcv_df.empty else None
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/timeframes")
async def get_timeframes():
    """Get list of available timeframes"""
    return {
        "timeframes": [
            {"value": "1m", "label": "1 Minute", "pandas": "1min"},
            {"value": "5m", "label": "5 Minutes", "pandas": "5min"},
            {"value": "15m", "label": "15 Minutes", "pandas": "15min"},
            {"value": "1H", "label": "1 Hour", "pandas": "1H"},
            {"value": "4H", "label": "4 Hours", "pandas": "4H"},
            {"value": "1D", "label": "1 Day", "pandas": "1D"}
        ]
    }


@app.get("/symbols")
async def get_symbols():
    """Get list of available symbols"""
    symbols = ['BTC', 'ETH', 'SOL', 'XRP']
    return {
        "symbols": symbols,
        "default": "BTC"
    }


@app.get("/stats")
async def get_stats(symbol: str = Query(..., description="Symbol name")):
    """Get statistics about available data for a symbol"""
    try:
        base_df = load_existing_ohlcv_data(symbol)
        
        if base_df is None or base_df.empty:
            return JSONResponse(
                status_code=404,
                content={"error": f"No data available for symbol {symbol}"}
            )
        
        return {
            "symbol": symbol,
            "total_candles": len(base_df),
            "start_time": int(base_df.index.min().timestamp()),
            "end_time": int(base_df.index.max().timestamp()),
            "date_range": {
                "start": base_df.index.min().isoformat(),
                "end": base_df.index.max().isoformat()
            },
            "price_range": {
                "min": float(base_df['low'].min()),
                "max": float(base_df['high'].max())
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    print("Starting TradingView-Style Charting API...")
    print("API will be available at: http://localhost:8001")
    print("Frontend should be served at: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8001)

