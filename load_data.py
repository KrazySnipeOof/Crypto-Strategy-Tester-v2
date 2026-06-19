"""
Data Loading Module
Loads CSV files from crypto csv data/ directory and converts to pandas DataFrames
"""

import pandas as pd
import glob
import os
from typing import Dict, Optional


def load_symbol_data(symbol: str, data_dir: str = "crypto csv data") -> Optional[pd.DataFrame]:
    """
    Load all CSV files for a given symbol and merge into a single DataFrame.
    
    Args:
        symbol: Symbol name (BTC, ETH, SOL, XRP)
        data_dir: Base directory containing the data folders
        
    Returns:
        DataFrame with DatetimeIndex and columns ['Open', 'High', 'Low', 'Close', 'Volume']
        Returns None if no files found or error occurs
    """
    try:
        # Construct file pattern
        symbol_dir = f"{symbol}USDT data"
        file_pattern = os.path.join(data_dir, symbol_dir, f"{symbol}USDT_*_minute.Last.txt")
        
        # Find all matching files
        files = glob.glob(file_pattern)
        
        if not files:
            print(f"Warning: No files found for {symbol}")
            return None
        
        print(f"Loading {len(files)} files for {symbol}...")
        
        # Parse each file
        dfs = []
        for file in files:
            try:
                df = pd.read_csv(
                    file,
                    delimiter=';',
                    header=None,
                    names=['Datetime', 'Open', 'High', 'Low', 'Close', 'Volume'],
                    on_bad_lines='skip'  # Skip corrupted lines
                )
                
                # Convert datetime column
                df['Datetime'] = pd.to_datetime(df['Datetime'], format='%Y%m%d %H%M%S', errors='coerce')
                df = df.dropna(subset=['Datetime'])  # Remove rows with invalid dates
                
                # Validate column count
                if df.shape[1] != 6:
                    print(f"Warning: Skipping {file} - incorrect column count")
                    continue
                    
                dfs.append(df)
            except Exception as e:
                print(f"Warning: Error reading {file}: {e}")
                continue
        
        if not dfs:
            print(f"Error: No valid data loaded for {symbol}")
            return None
        
        # Merge all DataFrames
        df = pd.concat(dfs, ignore_index=True)
        
        # Remove duplicates and sort
        df = df.drop_duplicates(subset=['Datetime']).sort_values('Datetime')
        
        # Set DatetimeIndex
        df = df.set_index('Datetime')
        
        # Ensure correct column order for backtesting.py
        df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
        
        # Remove any rows with missing values
        df = df.dropna()
        
        print(f"Loaded {len(df)} rows for {symbol} (from {df.index.min()} to {df.index.max()})")
        
        return df
        
    except Exception as e:
        print(f"Error loading data for {symbol}: {e}")
        return None


def load_all_symbols(symbols: list = ['BTC', 'ETH', 'SOL', 'XRP']) -> Dict[str, pd.DataFrame]:
    """
    Load data for all specified symbols.
    
    Args:
        symbols: List of symbol names to load
        
    Returns:
        Dictionary mapping symbol names to DataFrames
    """
    data_dict = {}
    
    for symbol in symbols:
        df = load_symbol_data(symbol)
        if df is not None and len(df) > 0:
            data_dict[symbol] = df
        else:
            print(f"Skipping {symbol} - no valid data")
    
    return data_dict


if __name__ == "__main__":
    # Test loading
    print("Testing data loading...")
    data = load_all_symbols()
    print(f"\nLoaded {len(data)} symbols: {list(data.keys())}")
    
    for symbol, df in data.items():
        print(f"\n{symbol}:")
        print(f"  Shape: {df.shape}")
        print(f"  Date range: {df.index.min()} to {df.index.max()}")
        print(f"  Columns: {list(df.columns)}")

