# Trading Dashboard - Local Server Setup

## Quick Start

### Option 1: Using the Python Server Script (Recommended)

1. **Start the server:**
   ```bash
   python serve_dashboard.py
   ```

2. **Access the dashboard:**
   - The dashboard will automatically open in your browser
   - Or manually navigate to: `http://localhost:8000/trading_dashboard_BTC.html`

3. **Stop the server:**
   - Press `Ctrl+C` in the terminal

### Option 2: Using Python's Built-in HTTP Server

1. **Start the server:**
   ```bash
   python -m http.server 8000 --bind localhost
   ```

2. **Access the dashboard:**
   - Open your browser and navigate to: `http://localhost:8000/trading_dashboard_BTC.html`

3. **Stop the server:**
   - Press `Ctrl+C` in the terminal

### Option 3: Using the Batch File (Windows)

1. **Double-click:** `start_server.bat`
2. **Access:** `http://localhost:8000/trading_dashboard_BTC.html`

## Dashboard URLs

Once the server is running, you can access:

- **BTC Dashboard:** http://localhost:8000/trading_dashboard_BTC.html
- **ETH Dashboard:** http://localhost:8000/trading_dashboard_ETH.html (if generated)
- **SOL Dashboard:** http://localhost:8000/trading_dashboard_SOL.html (if generated)
- **XRP Dashboard:** http://localhost:8000/trading_dashboard_XRP.html (if generated)

## Generating Dashboards for Other Symbols

To generate dashboards for other symbols:

```bash
python main.py ETH
python main.py SOL
python main.py XRP
```

Then access them via the URLs above.

## Troubleshooting

- **Port 8000 already in use?** 
  - Kill the process using port 8000, or
  - Modify `serve_dashboard.py` to use a different port (e.g., 8080)

- **Dashboard not found?**
  - Make sure you've generated the dashboard first: `python main.py BTC`
  - Check that `trading_dashboard_BTC.html` exists in the current directory

- **Server won't start?**
  - Make sure Python is installed and in your PATH
  - Try: `python --version` to verify Python is available

## Features

The dashboard includes:

- ✅ Daily Bias Calendar (heatmap showing weekday patterns)
- ✅ Interactive Candlestick Chart (price data visualization)
- ✅ Performance Statistics Table (Sharpe Ratio, Win Rate, Drawdown, etc.)
- ✅ Zoom and Pan functionality
- ✅ Interactive tooltips



