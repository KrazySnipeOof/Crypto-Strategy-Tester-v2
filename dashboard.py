"""
Dashboard Generation Module
Creates interactive Plotly dashboard with charts, bias calendar, and stats
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from typing import Dict, Optional
import bias_calendar


def create_dashboard(
    data: pd.DataFrame,
    symbol: str,
    backtest_results: Dict,
    bias_df: pd.DataFrame,
    trades_data: Optional[pd.DataFrame] = None,
    load_time: Optional[float] = None
) -> go.Figure:
    """
    Create interactive Plotly dashboard.
    
    Args:
        data: OHLCV DataFrame with DatetimeIndex (1-minute data)
        symbol: Symbol name (BTC, ETH, SOL, XRP)
        backtest_results: Dictionary with backtest performance metrics
        bias_df: DataFrame with daily bias by weekday
        trades_data: Optional DataFrame with trade entry/exit points
        load_time: Optional load time in seconds for performance indicator
        
    Returns:
        Plotly Figure object
    """
    # Create subplot layout with 3 rows and 3 columns
    # Row 1: Bias calendar (left) | Main chart (center) | Empty (right)
    # Row 2: Empty (left) | Main chart continues (center) | Empty (right)
    # Row 3: Empty (left) | Load Time (center) | Metrics table (right) - side by side
    
    fig = make_subplots(
        rows=3, cols=3,
        row_heights=[0.65, 0.30, 0.05],  # Calendar and chart larger, load/metrics smaller
        column_widths=[0.40, 0.40, 0.20],  # Calendar wider, chart and right column adjusted
        subplot_titles=(
            'Daily Bias Calendar',
            f'{symbol} Price Chart (1-minute)',
            '',  # Top right - empty
            '',  # Middle left - empty
            '',  # Chart continues
            '',  # Middle right - empty
            '',  # Bottom left - empty
            'Load Time',  # Bottom center - load time
            'Performance Statistics'  # Bottom right - metrics next to load time
        ),
        specs=[
            [{"type": "heatmap"}, {"type": "scatter", "secondary_y": False}, None],
            [None, {"type": "scatter"}, None],
            [None, {"type": "indicator"}, {"type": "table"}]
        ],
        vertical_spacing=0.08,
        horizontal_spacing=0.08
    )
    
    # 1. Add Daily Bias Calendar (Top Left, Row 1, Col 1) - EXPANDED
    z_values = [[bias_df['Avg Return (%)'].values.tolist()]]
    x_values = bias_df['Weekday'].values.tolist()
    text_values = [[f"{val:.2f}%" for val in bias_df['Avg Return (%)'].values]]
    
    fig.add_trace(
        go.Heatmap(
            z=z_values,
            x=x_values,
            y=['Average Return (%)'],
            text=text_values,
            texttemplate='%{text}',
            textfont={'size': 13},
            colorscale=[
                [0, 'red'],
                [0.5, 'yellow'],
                [1, 'green']
            ],
            zmid=0,
            colorbar=dict(title="Return (%)", x=0.33, len=0.5),
            hovertemplate='%{x}<br>Return: %{text}<extra></extra>',
            showscale=True
        ),
        row=1, col=1
    )
    
    # 2. Add Main Candlestick Chart (Center, Row 1-2, Col 2)
    # Limit to last 5000 candles for performance (about 3.5 days of 1-minute data)
    # Users can still zoom/pan, and Plotly handles this efficiently
    # For full historical data, use the TradingView charting tool instead
    display_data = data.tail(5000) if len(data) > 5000 else data
    
    fig.add_trace(
        go.Candlestick(
            x=display_data.index,
            open=display_data['Open'],
            high=display_data['High'],
            low=display_data['Low'],
            close=display_data['Close'],
            name=symbol,
            increasing_line_color='#26a69a',
            decreasing_line_color='#ef5350'
        ),
        row=1, col=2
    )
    
    # Add trade markers if provided - filter to display range
    if trades_data is not None and len(trades_data) > 0:
        # Filter trades to only those within the display range
        display_start = display_data.index.min()
        display_end = display_data.index.max()
        display_trades = trades_data[(trades_data.index >= display_start) & (trades_data.index <= display_end)]
        
        buy_trades = display_trades[display_trades['Type'] == 'Buy']
        if len(buy_trades) > 0:
            fig.add_trace(
                go.Scatter(
                    x=buy_trades.index,
                    y=buy_trades['Price'],
                    mode='markers',
                    marker=dict(symbol='triangle-up', size=8, color='green', line=dict(width=1, color='white')),
                    name='Buy',
                    showlegend=True
                ),
                row=1, col=2
            )
        
        sell_trades = display_trades[display_trades['Type'] == 'Sell']
        if len(sell_trades) > 0:
            fig.add_trace(
                go.Scatter(
                    x=sell_trades.index,
                    y=sell_trades['Price'],
                    mode='markers',
                    marker=dict(symbol='triangle-down', size=8, color='red', line=dict(width=1, color='white')),
                    name='Sell',
                    showlegend=True
                ),
                row=1, col=2
            )
    
    # 3. Add Load Time Indicator (Bottom Center, Row 3, Col 2) - UNDER CHART
    if load_time is None:
        load_time = 0.0
    
    fig.add_trace(
        go.Indicator(
            mode="number+gauge",
            value=load_time,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Load Time (s)", 'font': {'size': 9}},
            gauge={
                'axis': {'range': [0, 5], 'tickfont': {'size': 6}},
                'bar': {'color': "lightblue"},
                'steps': [
                    {'range': [0, 1], 'color': "rgba(100, 200, 100, 0.3)"},
                    {'range': [1, 3], 'color': "rgba(200, 200, 100, 0.3)"},
                    {'range': [3, 5], 'color': "rgba(200, 100, 100, 0.3)"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 1.5},
                    'thickness': 0.5,
                    'value': 3
                }
            },
            number={'font': {'size': 10, 'color': 'rgb(150, 200, 255)'}},
            title_font={'size': 9, 'color': 'rgb(200, 200, 200)'}
        ),
        row=3, col=2
    )
    
    # 4. Add Performance Statistics Table (Bottom Right, Row 3, Col 3) - NEXT TO LOAD TIME
    stats_data = prepare_stats_table(backtest_results)
    
    fig.add_trace(
        go.Table(
            header=dict(
                values=['Metric', 'Value'],
                fill_color='rgb(40, 40, 40)',
                align='left',
                font=dict(size=9, color='rgb(255, 255, 255)'),
                line=dict(color='rgb(60, 60, 60)', width=0.5),
                height=20
            ),
            cells=dict(
                values=[stats_data['Metric'], stats_data['Value']],
                fill_color=[['rgb(30, 30, 30)', 'rgb(35, 35, 35)']],
                align='left',
                font=dict(size=8, color='rgb(200, 200, 200)'),
                line=dict(color='rgb(50, 50, 50)', width=0.5),
                height=16  # Very compact
            ),
            columnwidth=[0.5, 0.5]  # Equal widths, close together
        ),
        row=3, col=3
    )
    
    # Update layout with dark theme - NO RANGESLIDER
    fig.update_layout(
        title_text=f'Trading Dashboard - {symbol} (1-minute data)',
        title_x=0.5,
        title_font=dict(size=18, color='rgb(255, 255, 255)'),
        height=1000,
        showlegend=True,
        xaxis_rangeslider_visible=False,  # Remove rangeslider/overview chart
        template='plotly_dark',
        paper_bgcolor='rgb(20, 20, 20)',
        plot_bgcolor='rgb(0, 0, 0)',  # Pure black like TradingView
        font=dict(color='rgb(200, 200, 200)'),
        legend=dict(
            bgcolor='rgba(0, 0, 0, 0.5)',
            bordercolor='rgba(255, 255, 255, 0.2)',
            borderwidth=1,
            font=dict(color='rgb(200, 200, 200)'),
            x=0.98,
            y=0.98,
            xanchor='right',
            yanchor='top'
        ),
        annotations=[
            # Currency selector annotation
            dict(
                text=f"Currency: {symbol}",
                showarrow=False,
                xref="paper",
                yref="paper",
                x=0.95,
                y=0.95,
                xanchor="left",
                yanchor="top",
                bgcolor="rgba(40, 40, 40, 0.8)",
                bordercolor="rgba(255, 255, 255, 0.3)",
                borderwidth=1,
                font=dict(size=10, color='rgb(200, 200, 200)')
            ),
            # Timeframe selector annotation
            dict(
                text="Timeframe: 1m",
                showarrow=False,
                xref="paper",
                yref="paper",
                x=0.95,
                y=0.92,
                xanchor="left",
                yanchor="top",
                bgcolor="rgba(40, 40, 40, 0.8)",
                bordercolor="rgba(255, 255, 255, 0.3)",
                borderwidth=1,
                font=dict(size=10, color='rgb(200, 200, 200)')
            )
        ]
    )
    
    # Update axes with dark theme - only for main chart (row 1, col 2)
    fig.update_xaxes(
        title_text="Date/Time",
        row=1, col=2,
        gridcolor='rgba(255, 255, 255, 0.1)',
        linecolor='rgba(255, 255, 255, 0.3)',
        title_font=dict(size=12, color='rgb(200, 200, 200)'),
        tickfont=dict(size=10, color='rgb(180, 180, 180)'),
        rangeslider_visible=False  # Ensure no rangeslider
    )
    
    # Also update for row 2 to ensure no rangeslider
    fig.update_xaxes(
        rangeslider_visible=False,
        row=2, col=2
    )
    
    fig.update_yaxes(
        title_text="Price (USD)",
        row=1, col=2,
        gridcolor='rgba(255, 255, 255, 0.1)',
        linecolor='rgba(255, 255, 255, 0.3)',
        title_font=dict(size=12, color='rgb(200, 200, 200)'),
        tickfont=dict(size=10, color='rgb(180, 180, 180)')
    )
    
    return fig


def create_unified_dashboard(
    all_data: Dict[str, pd.DataFrame],
    all_results: Dict[str, Dict],
    all_bias: Dict[str, pd.DataFrame],
    all_trades: Optional[Dict[str, pd.DataFrame]] = None,
    load_time: Optional[float] = None
) -> go.Figure:
    """
    Create unified dashboard with all symbols and a selector to switch between them.
    
    Args:
        all_data: Dictionary mapping symbol names to OHLCV DataFrames
        all_results: Dictionary mapping symbol names to backtest results
        all_bias: Dictionary mapping symbol names to bias DataFrames
        all_trades: Optional dictionary mapping symbol names to trade DataFrames
        load_time: Optional load time in seconds
        
    Returns:
        Plotly Figure object with dropdown selector
    """
    if not all_data:
        raise ValueError("No data provided")
    
    symbols = list(all_data.keys())
    default_symbol = symbols[0]
    
    # Prepare data for each symbol (limit to 5000 candles for performance)
    symbol_data = {}
    symbol_trades = {}
    
    for symbol in symbols:
        data = all_data[symbol]
        display_data = data.tail(5000) if len(data) > 5000 else data
        symbol_data[symbol] = display_data
        
        if all_trades and symbol in all_trades and all_trades[symbol] is not None:
            trades = all_trades[symbol]
            display_start = display_data.index.min()
            display_end = display_data.index.max()
            display_trades = trades[(trades.index >= display_start) & (trades.index <= display_end)]
            symbol_trades[symbol] = display_trades if len(display_trades) > 0 else None
        else:
            symbol_trades[symbol] = None
    
    # Create subplot layout with volume chart
    # Row 1: Bias calendar | Price chart | Empty
    # Row 2: Empty | Price chart continues | Stats table
    # Row 3: Empty | Volume chart | Load time
    fig = make_subplots(
        rows=3, cols=3,
        row_heights=[0.55, 0.30, 0.15],  # More space for price chart, volume below
        column_widths=[0.40, 0.40, 0.20],
        subplot_titles=(
            'Daily Bias Calendar',
            f'{default_symbol} Price Chart (1-minute)',
            '',
            '',
            '',
            'Performance Statistics',
            '',
            'Volume',
            'Load Time'
        ),
        specs=[
            [{"type": "heatmap"}, {"type": "scatter", "secondary_y": False}, None],
            [None, {"type": "scatter"}, {"type": "table"}],
            [None, {"type": "bar"}, {"type": "xy"}]
        ],
        vertical_spacing=0.08,
        horizontal_spacing=0.08
    )
    
    # Add traces for all symbols (initially hidden except default)
    for symbol in symbols:
        data = symbol_data[symbol]
        is_visible = (symbol == default_symbol)
        
        # Candlestick chart - True TradingView style
        # TradingView uses specific colors: teal for up, red for down
        fig.add_trace(
            go.Candlestick(
                x=data.index,
                open=data['Open'],
                high=data['High'],
                low=data['Low'],
                close=data['Close'],
                name=symbol,
                increasing_line_color='#26a69a',  # TradingView teal
                decreasing_line_color='#ef5350',  # TradingView red
                increasing_fillcolor='#26a69a',
                decreasing_fillcolor='#ef5350',
                line=dict(width=0.5),  # Thinner lines like TradingView
                whiskerwidth=0.5,  # Thinner wicks
                visible=is_visible
            ),
            row=1, col=2
        )
        
        # Volume bars - TradingView style with proper coloring
        # Color matches the candle: green if close > open, red if close < open
        volume_colors = []
        for idx in range(len(data)):
            if data['Close'].iloc[idx] >= data['Open'].iloc[idx]:
                volume_colors.append('#26a69a')  # Green/teal for bullish
            else:
                volume_colors.append('#ef5350')  # Red for bearish
        
        fig.add_trace(
            go.Bar(
                x=data.index,
                y=data['Volume'],
                name=f'{symbol} Volume',
                marker=dict(
                    color=volume_colors,
                    line=dict(width=0)
                ),
                opacity=0.4,  # More transparent like TradingView
                showlegend=False,
                visible=is_visible
            ),
            row=3, col=2
        )
        
        # Trade markers
        if symbol_trades[symbol] is not None:
            trades = symbol_trades[symbol]
            buy_trades = trades[trades['Type'] == 'Buy']
            sell_trades = trades[trades['Type'] == 'Sell']
            
            if len(buy_trades) > 0:
                fig.add_trace(
                    go.Scatter(
                        x=buy_trades.index,
                        y=buy_trades['Price'],
                        mode='markers',
                        marker=dict(symbol='triangle-up', size=8, color='green', line=dict(width=1, color='white')),
                        name=f'{symbol} Buy',
                        showlegend=False,
                        visible=is_visible
                    ),
                    row=1, col=2
                )
            
            if len(sell_trades) > 0:
                fig.add_trace(
                    go.Scatter(
                        x=sell_trades.index,
                        y=sell_trades['Price'],
                        mode='markers',
                        marker=dict(symbol='triangle-down', size=8, color='red', line=dict(width=1, color='white')),
                        name=f'{symbol} Sell',
                        showlegend=False,
                        visible=is_visible
                    ),
                    row=1, col=2
                )
    
    # Add bias calendars for all symbols (initially hidden except default)
    for symbol in symbols:
        bias_df = all_bias[symbol]
        z_values = [[bias_df['Avg Return (%)'].values.tolist()]]
        x_values = bias_df['Weekday'].values.tolist()
        text_values = [[f"{val:.2f}%" for val in bias_df['Avg Return (%)'].values]]
        is_visible = (symbol == default_symbol)
        
        fig.add_trace(
            go.Heatmap(
                z=z_values,
                x=x_values,
                y=['Average Return (%)'],
                text=text_values,
                texttemplate='%{text}',
                textfont={'size': 13},
                colorscale=[[0, 'red'], [0.5, 'yellow'], [1, 'green']],
                zmid=0,
                colorbar=dict(title="Return (%)", x=0.33, len=0.5),
                hovertemplate='%{x}<br>Return: %{text}<extra></extra>',
                showscale=True,
                visible=is_visible
            ),
            row=1, col=1
        )
    
    # Add stats tables for all symbols (initially hidden except default)
    for symbol in symbols:
        stats_data = prepare_stats_table(all_results[symbol])
        is_visible = (symbol == default_symbol)
        
        fig.add_trace(
            go.Table(
                header=dict(
                    values=['Metric', 'Value'],
                    fill_color='rgb(40, 40, 40)',
                    align='left',
                    font=dict(size=9, color='rgb(255, 255, 255)'),
                    line=dict(color='rgb(60, 60, 60)', width=0.5),
                    height=20
                ),
                cells=dict(
                    values=[stats_data['Metric'], stats_data['Value']],
                    fill_color=[['rgb(30, 30, 30)', 'rgb(35, 35, 35)']],
                    align='left',
                    font=dict(size=8, color='rgb(200, 200, 200)'),
                    line=dict(color='rgb(50, 50, 50)', width=0.5),
                    height=16
                ),
                columnwidth=[0.5, 0.5],
                visible=is_visible
            ),
            row=2, col=3
        )
    
    # Load time will be added as annotation in layout
    if load_time is None:
        load_time = 0.0
    
    # Create dropdown menu buttons
    buttons = []
    for symbol in symbols:
        # Calculate visibility array
        # Trace order:
        # 1. Candlestick charts (one per symbol)
        # 2. Trade markers (up to 2 per symbol: buy and sell)
        # 3. Bias calendars (one per symbol)
        # 4. Stats tables (one per symbol)
        # 5. Load time indicator (always visible)
        visibility = []
        
        # All candlestick traces
        for s in symbols:
            visibility.append(s == symbol)
        
        # All volume bar traces
        for s in symbols:
            visibility.append(s == symbol)
        
        # All trade marker traces
        for s in symbols:
            if symbol_trades[s] is not None:
                trades = symbol_trades[s]
                buy_count = len(trades[trades['Type'] == 'Buy'])
                sell_count = len(trades[trades['Type'] == 'Sell'])
                visibility.append(s == symbol and buy_count > 0)
                visibility.append(s == symbol and sell_count > 0)
            else:
                visibility.append(False)
                visibility.append(False)
        
        # All bias calendar traces
        for s in symbols:
            visibility.append(s == symbol)
        
        # All stats table traces
        for s in symbols:
            visibility.append(s == symbol)
        
        # No load time trace (it's an annotation now)
        
        # Create button
        buttons.append(
            dict(
                label=symbol,
                method="update",
                args=[
                    {"visible": visibility},
                    {
                        "title": f"Trading Dashboard - {symbol} (1-minute data)",
                        "annotations": [
                            dict(
                                text=f"Currency: {symbol}",
                                showarrow=False,
                                xref="paper",
                                yref="paper",
                                x=0.95,
                                y=0.95,
                                xanchor="left",
                                yanchor="top",
                                bgcolor="rgba(40, 40, 40, 0.8)",
                                bordercolor="rgba(255, 255, 255, 0.3)",
                                borderwidth=1,
                                font=dict(size=10, color='rgb(200, 200, 200)')
                            )
                        ]
                    }
                ]
            )
        )
    
    # Update layout
    fig.update_layout(
        title_text=f'Trading Dashboard - {default_symbol} (1-minute data)',
        title_x=0.5,
        title_font=dict(size=18, color='rgb(255, 255, 255)'),
        height=1000,
        showlegend=False,  # Hide legend for cleaner TradingView look
        xaxis_rangeslider_visible=False,
        template='plotly_dark',
        paper_bgcolor='rgb(13, 23, 33)',  # TradingView dark blue background
        plot_bgcolor='rgb(13, 23, 33)',  # TradingView dark blue background
        font=dict(color='rgb(200, 200, 200)', family='Arial, sans-serif'),
        hovermode='x unified',  # TradingView-style hover
        updatemenus=[
            dict(
                type="dropdown",
                direction="down",
                showactive=True,
                x=0.02,
                xanchor="left",
                y=1.02,
                yanchor="top",
                buttons=buttons,
                bgcolor="rgba(40, 40, 40, 0.8)",
                bordercolor="rgba(255, 255, 255, 0.3)",
                borderwidth=1,
                font=dict(color='rgb(200, 200, 200)', size=12)
            )
        ],
        annotations=[
            dict(
                text=f"Currency: {default_symbol}",
                showarrow=False,
                xref="paper",
                yref="paper",
                x=0.95,
                y=0.95,
                xanchor="left",
                yanchor="top",
                bgcolor="rgba(40, 40, 40, 0.8)",
                bordercolor="rgba(255, 255, 255, 0.3)",
                borderwidth=1,
                font=dict(size=10, color='rgb(200, 200, 200)')
            ),
            dict(
                text="Timeframe: 1m",
                showarrow=False,
                xref="paper",
                yref="paper",
                x=0.95,
                y=0.92,
                xanchor="left",
                yanchor="top",
                bgcolor="rgba(40, 40, 40, 0.8)",
                bordercolor="rgba(255, 255, 255, 0.3)",
                borderwidth=1,
                font=dict(size=10, color='rgb(200, 200, 200)')
            ),
            dict(
                text=f"Load Time: {load_time:.3f}s",
                showarrow=False,
                xref="paper",
                yref="paper",
                x=0.82,
                y=0.02,
                xanchor="left",
                yanchor="bottom",
                bgcolor="rgba(40, 40, 40, 0.8)",
                bordercolor="rgba(255, 255, 255, 0.3)",
                borderwidth=1,
                font=dict(size=9, color='rgb(150, 200, 255)')
            )
        ]
    )
    
    # Update axes - True TradingView style
    # TradingView uses very subtle grid lines and clean axes
    fig.update_xaxes(
        title_text="",
        row=1, col=2,
        gridcolor='rgba(255, 255, 255, 0.03)',  # Very subtle grid
        showgrid=True,
        showline=False,
        zeroline=False,
        tickfont=dict(size=10, color='rgb(170, 170, 170)'),
        rangeslider_visible=False,
        mirror=True
    )
    
    fig.update_xaxes(
        title_text="",
        row=2, col=2,
        gridcolor='rgba(255, 255, 255, 0.03)',
        showgrid=True,
        showline=False,
        zeroline=False,
        tickfont=dict(size=10, color='rgb(170, 170, 170)'),
        rangeslider_visible=False,
        mirror=True
    )
    
    # Volume chart x-axis
    fig.update_xaxes(
        title_text="",
        row=3, col=2,
        gridcolor='rgba(255, 255, 255, 0.03)',
        showgrid=False,
        showline=False,
        tickfont=dict(size=9, color='rgb(170, 170, 170)'),
        mirror=True
    )
    
    # Price y-axis - Right side like TradingView
    fig.update_yaxes(
        title_text="Price (USD)",
        row=1, col=2,
        side='right',
        gridcolor='rgba(255, 255, 255, 0.03)',
        showgrid=True,
        showline=False,
        zeroline=False,
        tickfont=dict(size=10, color='rgb(170, 170, 170)'),
        title_font=dict(size=11, color='rgb(200, 200, 200)'),
        mirror=True
    )
    
    # Volume y-axis
    fig.update_yaxes(
        title_text="Volume",
        row=3, col=2,
        side='right',
        gridcolor='rgba(255, 255, 255, 0.03)',
        showgrid=False,
        showline=False,
        tickfont=dict(size=9, color='rgb(170, 170, 170)'),
        title_font=dict(size=10, color='rgb(200, 200, 200)'),
        mirror=True
    )
    
    return fig


def prepare_stats_table(results: Dict) -> Dict[str, list]:
    """
    Prepare performance statistics for table display.
    
    Args:
        results: Dictionary with backtest results
        
    Returns:
        Dictionary with 'Metric' and 'Value' lists
    """
    metrics = []
    values = []
    
    # Extract key metrics
    key_metrics = [
        ('Sharpe Ratio', 'Sharpe Ratio'),
        ('Win Rate (%)', 'Win Rate [%]'),
        ('Max Drawdown (%)', 'Max. Drawdown [%]'),
        ('Total Return (%)', 'Return [%]'),
        ('Number of Trades', '# Trades'),
        ('Avg Trade (%)', 'Avg. Trade [%]'),
        ('Best Trade (%)', 'Best Trade [%]'),
        ('Worst Trade (%)', 'Worst Trade [%]')
    ]
    
    for display_name, key in key_metrics:
        if key in results:
            value = results[key]
            if isinstance(value, (int, float)):
                if 'Rate' in display_name or 'Return' in display_name or 'Trade' in display_name:
                    values.append(f"{value:.2f}%")
                elif 'Ratio' in display_name:
                    values.append(f"{value:.3f}")
                else:
                    values.append(f"{value:.0f}")
            else:
                values.append(str(value))
            metrics.append(display_name)
    
    return {'Metric': metrics, 'Value': values}


def save_dashboard(fig: go.Figure, filename: str = "trading_dashboard.html") -> None:
    """
    Save dashboard to HTML file.
    
    Args:
        fig: Plotly Figure object
        filename: Output filename
    """
    # Use CDN instead of embedding Plotly to reduce file size
    # This makes the file much smaller and loads faster
    fig.write_html(
        filename,
        include_plotlyjs='cdn',  # Load Plotly from CDN instead of embedding
        config={'displayModeBar': True, 'displaylogo': False}
    )
    print(f"Dashboard saved to {filename}")


if __name__ == "__main__":
    print("Dashboard module - use via main.py")
