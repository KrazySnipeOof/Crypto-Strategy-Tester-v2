"""
Main Orchestration Script
Loads data, runs backtests, computes bias, and generates dashboard
"""

import load_data
import strategy
import bias_calendar
import dashboard
from backtesting import Backtest
import pandas as pd
import sys
import time


def extract_trades_from_backtest(results) -> pd.DataFrame:
    """
    Extract trade entry/exit points from backtest results.
    
    Args:
        results: Backtest results object
        
    Returns:
        DataFrame with trade entry/exit points
    """
    trades = []
    
    try:
        # Get trade history from results
        if hasattr(results, '_trades') and results._trades is not None:
            for trade in results._trades:
                entry_time = trade.entry_time if hasattr(trade, 'entry_time') else None
                exit_time = trade.exit_time if hasattr(trade, 'exit_time') else None
                entry_price = trade.entry_price if hasattr(trade, 'entry_price') else None
                exit_price = trade.exit_price if hasattr(trade, 'exit_price') else None
                
                if entry_time and entry_price:
                    trades.append({
                        'Datetime': entry_time,
                        'Price': entry_price,
                        'Type': 'Buy'
                    })
                if exit_time and exit_price:
                    trades.append({
                        'Datetime': exit_time,
                        'Price': exit_price,
                        'Type': 'Sell'
                    })
    except Exception as e:
        # If we can't extract trades, return empty DataFrame
        pass
    
    if trades:
        trades_df = pd.DataFrame(trades)
        trades_df['Datetime'] = pd.to_datetime(trades_df['Datetime'])
        trades_df = trades_df.set_index('Datetime')
        return trades_df
    
    return pd.DataFrame()


def run_backtest(df: pd.DataFrame, symbol: str, strategy_class=None):
    """
    Run backtest on given data.
    
    Args:
        df: OHLCV DataFrame
        symbol: Symbol name
        strategy_class: Strategy class to use (default: SimpleMovingAverageStrategy)
        
    Returns:
        Tuple of (Backtest object, results dictionary)
    """
    if strategy_class is None:
        strategy_class = strategy.DefaultStrategy
    
    print(f"\nRunning backtest for {symbol}...")
    
    try:
        # Create backtest
        bt = Backtest(
            df,
            strategy_class,
            cash=10000,
            commission=0.002,  # 0.2% commission
            exclusive_orders=True
        )
        
        # Run backtest
        results = bt.run()
        
        # Extract key metrics
        results_dict = {
            'Sharpe Ratio': results['Sharpe Ratio'] if 'Sharpe Ratio' in results else 0,
            'Win Rate [%]': results['Win Rate [%]'] if 'Win Rate [%]' in results else 0,
            'Max. Drawdown [%]': results['Max. Drawdown [%]'] if 'Max. Drawdown [%]' in results else 0,
            'Return [%]': results['Return [%]'] if 'Return [%]' in results else 0,
            '# Trades': results['# Trades'] if '# Trades' in results else 0,
            'Avg. Trade [%]': results['Avg. Trade [%]'] if 'Avg. Trade [%]' in results else 0,
            'Best Trade [%]': results['Best Trade [%]'] if 'Best Trade [%]' in results else 0,
            'Worst Trade [%]': results['Worst Trade [%]'] if 'Worst Trade [%]' in results else 0
        }
        
        print(f"Backtest completed for {symbol}")
        print(f"  Sharpe Ratio: {results_dict['Sharpe Ratio']:.3f}")
        print(f"  Win Rate: {results_dict['Win Rate [%]']:.2f}%")
        print(f"  Total Return: {results_dict['Return [%]']:.2f}%")
        print(f"  Number of Trades: {results_dict['# Trades']}")
        
        return bt, results_dict
        
    except Exception as e:
        print(f"Error running backtest for {symbol}: {e}")
        import traceback
        traceback.print_exc()
        return None, {}


def main(all_symbols: bool = True):
    """
    Main execution function.
    
    Args:
        all_symbols: If True, load all symbols into one dashboard. If False, load single symbol.
    """
    print("=" * 60)
    print("Trading Dashboard Generator")
    print("=" * 60)
    
    symbols = ['BTC', 'ETH', 'SOL', 'XRP']
    all_data = {}
    all_results = {}
    all_bias = {}
    all_trades = {}
    
    start_time = time.time()
    
    # Step 1: Load data for all symbols
    print(f"\n[Step 1] Loading data for all symbols...")
    for symbol in symbols:
        print(f"\n  Loading {symbol}...")
        data = load_data.load_symbol_data(symbol)
        
        if data is None or len(data) == 0:
            print(f"  Warning: Could not load data for {symbol}, skipping...")
            continue
        
        print(f"  OK: Loaded {len(data)} rows for {symbol}")
        all_data[symbol] = data
        
        # Step 2: Run backtest
        print(f"  Running backtest for {symbol}...")
        bt, results = run_backtest(data, symbol)
        
        if bt is None:
            print(f"  Warning: Backtest failed for {symbol}, skipping...")
            continue
        
        all_results[symbol] = results
        
        # Step 3: Compute daily bias
        print(f"  Computing bias for {symbol}...")
        bias_df = bias_calendar.compute_daily_bias(data)
        all_bias[symbol] = bias_df
        
        # Step 4: Extract trade data
        try:
            trades_df = extract_trades_from_backtest(results)
            all_trades[symbol] = trades_df if len(trades_df) > 0 else None
        except:
            all_trades[symbol] = None
    
    if not all_data:
        print("Error: No data loaded for any symbol")
        sys.exit(1)
    
    print(f"\nOK: Loaded data for {len(all_data)} symbol(s): {list(all_data.keys())}")
    
    # Step 5: Generate unified dashboard
    print(f"\n[Step 5] Generating unified dashboard...")
    try:
        # Calculate load time
        load_time = time.time() - start_time
        
        fig = dashboard.create_unified_dashboard(
            all_data=all_data,
            all_results=all_results,
            all_bias=all_bias,
            all_trades=all_trades,
            load_time=load_time
        )
        
        # Save dashboard
        filename = "trading_dashboard_all.html"
        dashboard.save_dashboard(fig, filename)
        print(f"OK: Dashboard saved to {filename}")
        
    except Exception as e:
        print(f"Error generating dashboard: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Dashboard generation complete!")
    print("=" * 60)
    print(f"\nOpen {filename} in your browser to view the dashboard.")
    print(f"Available symbols: {', '.join(all_data.keys())}")


if __name__ == "__main__":
    # Always load all symbols into one unified dashboard
    main(all_symbols=True)

