# Quick Start Guide - TradingView-Style Charting Tool

## Installation (One-Time Setup)

1. **Install Python dependencies**:
```bash
pip install -r requirements.txt
```

This will install:
- FastAPI (backend framework)
- Uvicorn (ASGI server)
- Pandas, NumPy (data processing)
- Other existing dependencies

## Running the Charting Tool

### Option 1: Use the Startup Scripts (Easiest)

**Windows**:
```bash
start_charting.bat
```

**Linux/Mac**:
```bash
chmod +x start_charting.sh
./start_charting.sh
```

### Option 2: Manual Start (Two Terminals)

**Terminal 1 - Backend API**:
```bash
python charting_backend.py
```
Backend runs on: http://localhost:8001

**Terminal 2 - Frontend Server**:
```bash
python serve_charting_frontend.py
```
Frontend opens at: http://localhost:8000/charting_frontend.html

## Using the Chart

1. **Select Symbol**: Use the dropdown to choose BTC, ETH, SOL, or XRP
2. **Select Timeframe**: Click timeframe buttons (1m, 5m, 15m, 1H, 4H, 1D)
3. **Interact with Chart**:
   - **Zoom**: Mouse wheel or pinch gesture
   - **Pan**: Click and drag
   - **Crosshair**: Hover to see OHLCV values
   - **Reset**: Double-click chart
4. **Toggle Moving Average**: Check "MA(20)" to show/hide 20-period moving average

## Features

✅ Multiple timeframes (1m to 1D)  
✅ Interactive zoom and pan  
✅ Crosshair tooltip with OHLCV  
✅ Volume histogram  
✅ Moving average overlay  
✅ Dark TradingView-style theme  

## Troubleshooting

**"ModuleNotFoundError: No module named 'fastapi'"**
- Run: `pip install -r requirements.txt`

**"Connection refused" or "Failed to fetch"**
- Make sure backend is running on port 8001
- Check that `charting_backend.py` started successfully

**"No data available"**
- Verify data files exist in `crypto csv data/` directory
- Check symbol name matches available data (BTC, ETH, SOL, XRP)

**Chart not loading**
- Open browser console (F12) to see errors
- Verify API_BASE_URL in `charting_frontend.html` matches backend URL

## Next Steps

- See `README_CHARTING.md` for detailed documentation
- Customize symbols, timeframes, and styling
- Add your own tick CSV data support


