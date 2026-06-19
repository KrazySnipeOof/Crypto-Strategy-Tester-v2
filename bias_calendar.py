"""
Daily Bias Calendar Module
Computes daily bias (average returns by weekday) for visualization
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple


def compute_daily_bias(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute average daily return by weekday.
    
    Args:
        df: DataFrame with DatetimeIndex and 'Close' column
        
    Returns:
        DataFrame with weekday names and average returns
    """
    # Calculate daily returns
    df = df.copy()
    df['daily_return'] = df['Close'].pct_change()
    
    # Group by weekday and compute mean
    weekday_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    
    bias = df.groupby(df.index.day_name())['daily_return'].mean() * 100  # Convert to percentage
    
    # Ensure all weekdays are present (in case some days have no data)
    bias_df = pd.DataFrame({
        'Weekday': weekday_names,
        'Avg Return (%)': [bias.get(day, 0) for day in weekday_names]
    })
    
    return bias_df


def get_bias_color(value: float) -> str:
    """
    Get color code based on bias value.
    
    Args:
        value: Average return percentage
        
    Returns:
        Color name
    """
    if value > 0.5:
        return 'Green'
    elif value < -0.5:
        return 'Red'
    else:
        return 'Yellow'


def prepare_bias_heatmap_data(bias_df: pd.DataFrame) -> Dict:
    """
    Prepare data for Plotly heatmap visualization.
    
    Args:
        bias_df: DataFrame with weekday and average return
        
    Returns:
        Dictionary with data for heatmap
    """
    return {
        'z': [[bias_df['Avg Return (%)'].values.tolist()]],  # Single row heatmap
        'x': bias_df['Weekday'].values.tolist(),
        'y': ['Average Return (%)'],
        'text': [[f"{val:.2f}%" for val in bias_df['Avg Return (%)'].values]],
        'texttemplate': '%{text}',
        'textfont': {'size': 12},
        'colorscale': [
            [0, 'red'],
            [0.5, 'yellow'],
            [1, 'green']
        ],
        'zmid': 0,
        'colorbar': {'title': 'Return (%)'}
    }


def compute_bias_for_symbols(data_dict: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """
    Compute daily bias for all symbols.
    
    Args:
        data_dict: Dictionary mapping symbol names to DataFrames
        
    Returns:
        Dictionary mapping symbol names to bias DataFrames
    """
    bias_dict = {}
    
    for symbol, df in data_dict.items():
        try:
            bias_df = compute_daily_bias(df)
            bias_dict[symbol] = bias_df
            print(f"Computed bias for {symbol}")
        except Exception as e:
            print(f"Error computing bias for {symbol}: {e}")
    
    return bias_dict


if __name__ == "__main__":
    # Test bias computation
    import load_data
    
    print("Testing bias computation...")
    data = load_data.load_all_symbols(['BTC'])
    
    if 'BTC' in data:
        bias = compute_daily_bias(data['BTC'])
        print("\nDaily Bias for BTC:")
        print(bias)




