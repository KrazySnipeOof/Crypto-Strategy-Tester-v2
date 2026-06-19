# TradingView-Style Interactive Charting Tool

A professional-grade interactive candlestick charting tool built with TradingView Lightweight Charts, featuring multiple timeframes, zoom/pan, crosshair tooltips, volume histogram, and moving averages.

## Features

✅ **Multiple Timeframes**: 1m, 5m, 15m, 1H, 4H, 1D  
✅ **Interactive Charting**: Mouse wheel zoom, click-drag pan, crosshair  
✅ **Volume Histogram**: Volume bars below price chart  
✅ **Moving Average**: Toggleable 20-period MA overlay  
✅ **Multiple Symbols**: BTC, ETH, SOL, XRP  
✅ **Tick Data Support**: Can convert tick CSV data to OHLCV  
✅ **FastAPI Backend**: RESTful API for efficient data serving  
✅ **Professional UI**: Dark theme matching TradingView aesthetics  

## Architecture

### Tech Stack

- **Frontend**: TradingView Lightweight Charts (JavaScript)
- **Backend**: FastAPI (Python)
- **Data Processing**: Pandas for OHLCV conversion and resampling
- **Data Source**: Existing minute-level OHLCV data or tick CSV files

### Why Lightweight Charts?

- **Performance**: Handles millions of candles smoothly
- **TradingView Quality**: Same library used by TradingView
- **Interactivity**: Built-in zoom, pan, crosshair
- **Professional**: Industry-standard candlestick rendering

## Installation

1. **Install Dependencies**:
```bash
pip install -r requirements.txt
```

2. **Verify Data**:
   - The tool uses existing OHLCV data from `crypto csv data/` directory
   - Or provide tick CSV data (see Configuration section)

## Usage

### Quick Start

1. **Start the Backend API** (Terminal 1):
```bash
python charting_backend.py
```
The API will run on `http://localhost:8001`

2. **Start the Frontend Server** (Terminal 2):
```bash
python serve_charting_frontend.py
```
The frontend will open at `http://localhost:8000/charting_frontend.html`

### Using Tick CSV Data

If you have tick CSV data (timestamp, price, volume), you can use it instead:

1. **Prepare your tick CSV** with columns:
   - `timestamp` (UTC, ISO or epoch seconds)
   - `price`
   - `volume`

2. **Modify `charting_backend.py`**:
   - Update the `get_ohlcv_data()` function to point to your tick CSV
   - Or add a new endpoint that accepts tick CSV uploads

Example tick CSV format:
```csv
timestamp,price,volume
2024-01-01 00:00:00,50000.0,1.5
2024-01-01 00:00:01,50001.0,2.3
2024-01-01 00:00:02,49999.0,1.8
```

## Configuration

### Changing Symbols

Edit `charting_frontend.html`:
```javascript
<select id="symbolSelect">
    <option value="BTC">BTC</option>
    <option value="ETH">ETH</option>
    <!-- Add more symbols -->
</select>
```

And update the backend in `charting_backend.py`:
```python
@app.get("/symbols")
async def get_symbols():
    symbols = ['BTC', 'ETH', 'SOL', 'XRP', 'YOUR_SYMBOL']
    return {"symbols": symbols, "default": "BTC"}
```

### Changing Timeframes

Timeframes are defined in `charting_backend.py`:
```python
TIMEFRAME_MAP = {
    '1m': '1min',
    '5m': '5min',
    '15m': '15min',
    '1H': '1H',
    '4H': '4H',
    '1D': '1D'
}
```

Add more timeframes by:
1. Adding to `TIMEFRAME_MAP`
2. Adding buttons in `charting_frontend.html`
3. Updating the `/timeframes` endpoint

### Using Different CSV Format

If your tick CSV has different column names, modify `tick_to_ohlcv.py`:
```python
def load_tick_csv(
    file_path: str,
    timestamp_col: str = 'timestamp',  # Change this
    price_col: str = 'price',          # Change this
    volume_col: str = 'volume',        # Change this
    timestamp_format: Optional[str] = None
):
```

## API Endpoints

### `GET /candles`
Get OHLCV candles for a symbol and timeframe.

**Parameters**:
- `symbol` (required): Symbol name (e.g., BTC, ETH)
- `tf` (optional): Timeframe (1m, 5m, 15m, 1H, 4H, 1D) - default: 1m
- `start` (optional): Start timestamp (Unix seconds)
- `end` (optional): End timestamp (Unix seconds)
- `limit` (optional): Max candles to return (default: 5000)

**Response**:
```json
{
    "symbol": "BTC",
    "timeframe": "1D",
    "candles": [
        {
            "time": 1609459200,
            "open": 29000.0,
            "high": 29500.0,
            "low": 28800.0,
            "close": 29300.0,
            "volume": 1234.56
        }
    ],
    "count": 100,
    "start_time": 1609459200,
    "end_time": 1612137600
}
```

### `GET /timeframes`
Get list of available timeframes.

### `GET /symbols`
Get list of available symbols.

### `GET /stats?symbol=BTC`
Get statistics about available data for a symbol.

## Chart Interactions

- **Zoom**: Mouse wheel or pinch gesture
- **Pan**: Click and drag
- **Crosshair**: Hover to see OHLCV values
- **Reset View**: Double-click chart
- **Timeframe Switch**: Click timeframe buttons
- **Moving Average**: Toggle MA(20) checkbox

## Performance

- **Pre-aggregation**: OHLCV is computed once at startup and cached
- **Efficient Resampling**: Uses pandas resample for timeframe conversion
- **Lazy Loading**: Only loads visible data window
- **Optimized Rendering**: Lightweight Charts handles millions of candles efficiently

## File Structure

```
.
├── charting_backend.py          # FastAPI backend server
├── charting_frontend.html        # Frontend with Lightweight Charts
├── tick_to_ohlcv.py             # Tick data to OHLCV converter
├── serve_charting_frontend.py    # Frontend HTTP server
├── load_data.py                  # Existing data loader (used by backend)
├── requirements.txt              # Python dependencies
└── README_CHARTING.md            # This file
```

## Troubleshooting

### Backend won't start
- Check if port 8001 is available
- Verify all dependencies are installed: `pip install -r requirements.txt`

### Frontend can't connect to backend
- Ensure backend is running on port 8001
- Check CORS settings in `charting_backend.py`
- Verify API_BASE_URL in `charting_frontend.html` matches backend URL

### No data showing
- Check if data files exist in `crypto csv data/` directory
- Verify symbol name matches available data
- Check browser console for errors

### Chart is slow
- Reduce the `limit` parameter in API calls
- Use higher timeframes (1H, 4H, 1D) for faster loading
- Check data file sizes

## Extending the Tool

### Adding Indicators
Edit `charting_frontend.html` to add more indicators:
```javascript
// Add RSI example
const rsiSeries = priceChart.addLineSeries({
    color: '#ff9800',
    lineWidth: 1,
    title: 'RSI',
    priceScaleId: 'right',
});
```

### Adding More Timeframes
1. Update `TIMEFRAME_MAP` in `charting_backend.py`
2. Add button in `charting_frontend.html`
3. Update `/timeframes` endpoint

### Custom Styling
Modify the `<style>` section in `charting_frontend.html` to customize colors, fonts, and layout.

## License

This project is provided as-is for educational and trading analysis purposes.


