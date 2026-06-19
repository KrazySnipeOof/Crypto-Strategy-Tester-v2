# Prompt Optimization Results: Trading Dashboard Generator

## 📋 TASK DEFINITION
**Task Type**: Generation  
**Input Format**: (BTC, ETH, SOL, XRP) CSV data files in `crypto csv data/` directory  
**Output Format**: Complete, runnable Python project containing:
- Scripts to load CSV data into backtesting.py
- Strategy class implementation
- Daily bias calendar computation
- Interactive dashboard (Plotly/HTML) with chart, calendar panel, and performance stats

**Success Criteria**:
- Functional correctness: Scripts run without errors, correct CSV column structure, backtesting.py executes successfully
- Requirements coverage: All 4 symbols supported, 1-minute resolution data, daily bias calendar rendered, dashboard layout matches sketch

---

## 🔄 ITERATION 1

### PHASE 1: SEARCH (Generate 4 Candidates)

#### INITIAL PROMPT (Baseline)
```
Complete Backtesting.py Script Generator Prompt

Generate a comprehensive Python script using backtesting.py that:
1. Downloads/generates realistic 1-minute OHLCV bar-by-bar CSV data for BTC-USD, ETH-USD, SOL-USD, XRP-USD 
   covering the past 5 years (2021-01-01 to 2026-01-11)
2. Implements multi-timeframe strategies with daily bias calendar overlay
3. Produces publication-quality interactive charts matching the attached screenshot dashboard layout

## DATA REQUIREMENTS (Generate CSVs)
- 1-minute bars (~2.6M bars per symbol for 24/7 crypto)
- Columns: DateTime (UTC), Open, High, Low, Close, Volume
- Save as: btc_1m.csv, eth_1m.csv, sol_1m.csv, xrp_1m.csv
- Use yfinance/ccxt/polygon for real historical data OR synthetic generation with realistic volatility/volume profiles
- Include gaps/weekends for authenticity

## DASHBOARD LAYOUT (Match screenshot exactly)
- Top: Symbol selector (BTC, ETH, SOL, XRP)
- Left: Daily bias calendar heatmap (green/red/grey by day-of-week bias)
- Center: Main 1m candlestick + indicators + regime shading
- Right: Strategy controls + entry signals
- Bottom: Stats table (Sharpe, Win%, Drawdown, etc.)

## TRADING STRATEGY COMPONENTS
1. **Daily Bias Calendar** (computed from historical data):
   - Calculate avg daily return by day-of-week (Mon-Fri)
   - Color-code: Green(>0.5%), Yellow(-0.5%~0.5%), Red(<-0.5%)
   - Overlay bias strength on main chart

2. **Multi-Timeframe Regime Detection**:
   - 1m execution with 5m/15m/1H signals
   - Regime states: Trending (ADX>25), Ranging (BB squeeze), Volatile (ATR>2x avg)
   - Visual shading: Green(trend up), Red(trend down), Grey(range)

3. **Entry Signals**:
   - Higher TF EMA alignment (1H EMA10>EMA20>EMA50)
   - Lower TF momentum (5m RSI>50 + price>5m SMA)
   - Daily bias filter (only trade positive bias days)
   - Volume confirmation (>1.5x 20-period avg)

4. **Risk Management**:
   - 1% risk per trade (ATR-based position sizing)
   - 2% daily loss limit
   - Trailing stop (2x ATR)

## TECHNICAL IMPLEMENTATION
```python
from backtesting import Backtest, Strategy
from backtesting.lib import resample_apply, crossover
import pandas as pd
import numpy as np
import pandas_ta as ta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf  # or ccxt for 1m crypto
```

## BACKTESTING.PY OPTIMIZATIONS FOR 1M DATA
- Multi-TF resampling (indicators on 5m+, execution on 1m)
- Chunked processing (monthly chunks)
- Float32 arrays + Parquet I/O
- Vectorized init() precomputation
- SAMBO optimization for parameter efficiency

## VISUALIZATION REQUIREMENTS
1. **Main Chart**: 1m candles + regime shading + bias overlay
2. **Bias Calendar**: 5x5 heatmap (days × years) with avg returns
3. **Strategy Panel**: Live parameter controls + signal strength
4. **Stats Dashboard**: Real-time Sharpe/Sortino/Calmar + trade log
5. **Multi-symbol sync**: Toggle between BTC/ETH/SOL/XRP

## OUTPUT FILES
1. Raw 1m CSVs (btc_1m.csv, etc.)
2. Bias calendars (daily_bias_heatmap.html)
3. Interactive dashboard (trading_dashboard.html)
4. Backtest report (strategy_results.json)
5. Plotly charts with regime overlays

## DATA GENERATION CODE STRUCTURE
```python
def generate_1m_crypto_data(symbols, start='2021-01-01', end='2026-01-11'):
    for symbol in ['BTC-USD', 'ETH-USD', 'SOL-USD', 'XRP-USD']:
        # Use yfinance 1m (max 7 days) → stitch intervals
        # OR ccxt/polygon for full history
        df = fetch_historical_1m(symbol)
        df.to_csv(f'{symbol.lower().replace("-", "_")}_1m.csv')
    return data_dict

def compute_daily_bias(df):
    df['dow'] = df.index.day_name()
    bias = df.groupby('dow')['Close'].pct_change().mean()
    return bias_heatmap

STRATEGY CLASS TEMPLATE
python
class DashboardStrategy(Strategy):
    # Parameters for optimization
    ema_fast = 10
    ema_slow = 20
    rsi_period = 14
    bias_threshold = 0.002
    
    def init(self):
        # Multi-TF indicators (optimized)
        close_5m = resample_apply('5T', lambda x: x, self.data.Close)
        self.ema_fast_5m = self.I(ta.ema, close_5m, self.ema_fast)
        
        # Daily bias overlay
        self.daily_bias = self.I(compute_bias_signal, self.data)
        
        # Regime detection
        self.adx = self.I(ta.adx, self.data.High, self.data.Low, self.data.Close, 14)
    
    def next(self):
        # Entry logic with bias filter
        if (self.daily_bias > self.bias_threshold and
            crossover(self.data.Close, self.ema_fast_5m) and
            self.adx.adx > 25):
            self.buy()

PLOTLY DASHBOARD TEMPLATE
python
def create_dashboard(df, strategy_stats):
    fig = make_subplots(
        rows=4, cols=2,
        subplot_titles=('1m Chart + Regime', 'Daily Bias Calendar',
                       'Strategy Signals', 'Performance Stats',
                       'Volume Profile', 'Trade Log'),
        specs=[[{"secondary_y": False}, {"type": "heatmap"}],
               [{"type": "scatter"}, {"type": "table"}],
               [{"type": "bar"}, {"type": "indicator"}]]
    )
    
    # Candlestick + regime shading
    fig.add_candlestick(df.Open, df.High, df.Low, df.Close)
    
    # Bias calendar heatmap
    bias_data = compute_bias_heatmap(df)
    fig.add_heatmap(z=bias_data.values, x=bias_data.columns, y=bias_data.index)
    
    return fig

REQUIREMENTS
Handle 2.6M+ bars efficiently (chunking, float32, Parquet)
Real crypto 1m data (yfinance/ccxt/polygon/yadacoin)
Interactive Plotly dashboard matching screenshot layout
Regime visualization (color-coded background shading)
Daily bias calendar as clickable heatmap
Real-time strategy parameter optimization controls
Export all CSVs, HTML reports, JSON stats
Generate COMPLETE, RUNNABLE code with pip requirements.txt. Ensure 1m resolution execution with higher-TF signals per backtesting.py MTF docs.
```

#### CANDIDATE A: Constraint Enhancement

```
# Trading Dashboard Generator: Complete Python Project

## OBJECTIVE
Generate a complete, production-ready Python project that loads existing CSV data from `crypto csv data/` directory, runs backtesting.py strategies, computes daily bias metrics, and creates an interactive Plotly dashboard matching the provided sketch layout.

## CONSTRAINTS & REQUIREMENTS

### 1. DATA LOADING (CRITICAL)
- **Input**: CSV files in `crypto csv data/[SYMBOL]USDT data/` directories
- **Format**: Files named `[SYMBOL]USDT_YYYY_minute.Last.txt` with semicolon-separated values (YYYYMMDD HHMMSS;Open;High;Low;Close;Volume)
- **Required Symbols**: BTC, ETH, SOL, XRP
- **Processing**: Parse and merge all year files per symbol, convert to pandas DataFrame with DatetimeIndex
- **Output Format**: DataFrame columns: ['Open', 'High', 'Low', 'Close', 'Volume'] with DatetimeIndex in UTC
- **Edge Cases**: Handle missing files gracefully, skip corrupted lines, ensure chronological ordering
- **Memory**: Use chunked reading for large files if needed

### 2. BACKTESTING.PY INTEGRATION (MANDATORY)
- **Library**: Use `backtesting` Python package (pip install backtesting)
- **Strategy Class**: Must inherit from `backtesting.Strategy`
- **Data Format**: Convert DataFrame to backtesting.py format (OHLCV columns)
- **Execution**: Strategy must run without errors on loaded data
- **Performance**: Handle 1-minute data efficiently (may need resampling or chunking)
- **Error Handling**: Catch and report backtesting errors clearly

### 3. DAILY BIAS CALENDAR (REQUIRED FEATURE)
- **Computation**: Calculate average daily return by day-of-week (Monday=0 to Sunday=6)
- **Method**: Group by day of week, compute mean percentage return
- **Visualization**: Create heatmap with color scheme: Green (>0.5%), Yellow (-0.5% to 0.5%), Red (<-0.5%)
- **Layout**: Position as separate panel adjacent to main chart (left side per sketch)
- **Format**: Plotly heatmap or table, interactive tooltips showing exact values

### 4. INTERACTIVE DASHBOARD (LAYOUT SPECIFICATIONS)
- **Framework**: Use Plotly (plotly.graph_objects and plotly.subplots)
- **Layout Structure** (match sketch exactly):
  - **Top Row**: Symbol selector dropdown (BTC, ETH, SOL, XRP) + Chart title
  - **Left Panel**: Daily bias calendar heatmap
  - **Center Panel**: Main candlestick chart (1-minute resolution) with:
    - Candlestick visualization
    - Regime shading overlay (if implemented)
    - Trade markers (entry/exit points)
  - **Right Panel** (optional): Strategy controls or signal indicators
  - **Bottom Panel**: Performance statistics table
- **Output**: Save as HTML file (`trading_dashboard.html`) that opens in browser
- **Interactivity**: Enable zoom, pan, hover tooltips, symbol switching (if multi-symbol implemented)

### 5. PERFORMANCE STATISTICS (MANDATORY OUTPUT)
- **Metrics**: Include at minimum: Sharpe Ratio, Win Rate (%), Max Drawdown (%), Total Return (%), Number of Trades
- **Source**: Extract from backtesting.py results if available, or compute from trade history
- **Display**: Table format in dashboard bottom section
- **Format**: Readable numbers with appropriate decimal places

### 6. CODE STRUCTURE REQUIREMENTS
- **Modularity**: Separate files for: data loading, strategy definition, bias computation, dashboard creation
- **Main Script**: Entry point that orchestrates: load data → run backtest → compute bias → generate dashboard
- **Dependencies**: Include `requirements.txt` with all packages and versions
- **Documentation**: Add docstrings to functions and classes
- **Error Handling**: Try-except blocks for file I/O, data processing, visualization

### 7. VALIDATION & TESTING
- **Runability**: Code must execute end-to-end without user intervention
- **Data Validation**: Check DataFrame shape, column names, data types before backtesting
- **Output Validation**: Verify dashboard HTML file is created and opens correctly
- **Edge Cases**: Handle empty data, single-day data, missing columns gracefully

## EXPECTED OUTPUTS

1. **Python Scripts**:
   - `load_data.py`: CSV parsing and DataFrame creation
   - `strategy.py`: Backtesting strategy class
   - `bias_calendar.py`: Daily bias computation
   - `dashboard.py`: Plotly dashboard generation
   - `main.py`: Orchestration script

2. **Configuration**:
   - `requirements.txt`: Python dependencies

3. **Generated Files**:
   - `trading_dashboard.html`: Interactive dashboard

## SUCCESS CRITERIA CHECKLIST
- [ ] Scripts run without errors on Python 3.8+
- [ ] All 4 symbols (BTC, ETH, SOL, XRP) are loaded successfully
- [ ] Backtesting.py executes strategy without errors
- [ ] Daily bias calendar is computed and displayed
- [ ] Dashboard HTML file is generated and opens in browser
- [ ] Layout matches sketch (chart center, calendar left, stats bottom)
- [ ] Performance statistics are displayed

## TECHNICAL NOTES
- CSV files use semicolon (`;`) delimiter, not comma
- Date format: `YYYYMMDD HHMMSS` (e.g., "20240101 000000")
- Symbol folders: `BTCUSDT data`, `ETHUSDT data`, `SOLUSDT data`, `XRPUSDT data`
- File naming: `[SYMBOL]USDT_YYYY_minute.Last.txt`
```

#### CANDIDATE B: Instruction Rephrasing

```
Create a Python application that processes cryptocurrency trading data and generates a comprehensive backtesting dashboard.

## PRIMARY GOAL
Build a working system that takes CSV files containing minute-by-minute price data for four cryptocurrencies (BTC, ETH, SOL, XRP) and produces an interactive visualization dashboard with backtesting capabilities.

## DATA PROCESSING WORKFLOW
Your code should:
1. Read multiple CSV files organized in directory structure: `crypto csv data/[SYMBOL]USDT data/`
2. Parse files with semicolon-delimited format containing: timestamp, open price, high price, low price, close price, volume
3. Combine data from multiple year files per symbol into unified time series
4. Convert timestamps to proper datetime format and set as index
5. Validate data integrity (check for missing values, correct column structure)

## BACKTESTING IMPLEMENTATION
Utilize the `backtesting` library to:
- Define a strategy class extending the base Strategy class
- Prepare data in the required OHLCV format
- Execute backtest simulation on the loaded data
- Capture trade results and performance metrics

## BIAS CALENDAR FEATURE
Implement a daily bias analysis that:
- Analyzes historical price movements grouped by weekday
- Computes average percentage returns for each day (Monday through Sunday)
- Creates visual representation using color coding based on return magnitude
- Displays results as a heatmap or calendar view

## DASHBOARD CREATION
Generate an interactive web-based dashboard using Plotly that includes:
- Primary chart area showing candlestick price data
- Adjacent panel displaying the daily bias calendar
- Performance metrics section showing key statistics
- Layout that matches the provided reference sketch

## CODE ORGANIZATION
Structure your solution with clear separation of concerns:
- Data loading and preprocessing module
- Strategy definition module
- Bias calculation module
- Dashboard generation module
- Main execution script coordinating all components

## DELIVERABLES
Provide:
- Executable Python code that runs without manual intervention
- Dependency file listing required packages
- Generated HTML dashboard file that opens in a web browser
- Error handling for common failure scenarios

## TECHNICAL SPECIFICATIONS
- Input data: Semicolon-separated CSV files, timestamp format YYYYMMDD HHMMSS
- Data structure: Time series with Open, High, Low, Close, Volume columns
- Output format: HTML file with embedded interactive visualizations
- Required libraries: backtesting, pandas, plotly, numpy
```

#### CANDIDATE C: Example-Guided

```
# Trading Dashboard Generator with Examples

## TASK OVERVIEW
Generate a complete Python project that processes cryptocurrency CSV data, runs backtesting strategies, and creates an interactive dashboard.

## EXAMPLE USE CASE
**Input**: CSV files in `crypto csv data/BTCUSDT data/BTCUSDT_2024_minute.Last.txt`  
**Expected Output**: Interactive HTML dashboard showing price chart, daily bias calendar, and performance stats

## EXAMPLE FILE STRUCTURE
```
project/
├── load_data.py          # Parses CSV files
├── strategy.py           # Defines backtesting strategy
├── compute_bias.py       # Calculates daily bias
├── create_dashboard.py   # Generates Plotly dashboard
├── main.py              # Runs everything
└── requirements.txt     # Dependencies
```

## EXAMPLE DATA FORMAT
**Input CSV line**: `20240101 000000;42283.58;42298.62;42261.02;42298.61;35.92724`  
**Parsed DataFrame**:
```
DatetimeIndex           Open     High      Low     Close    Volume
2024-01-01 00:00:00  42283.58  42298.62  42261.02  42298.61  35.92724
```

## EXAMPLE STRATEGY STRUCTURE
```python
from backtesting import Backtest, Strategy
import pandas as pd

class SimpleStrategy(Strategy):
    def init(self):
        # Initialize indicators here
        pass
    
    def next(self):
        # Trading logic here
        if some_condition:
            self.buy()
        elif other_condition:
            self.sell()

# Usage
bt = Backtest(data, SimpleStrategy, cash=10000)
results = bt.run()
```

## EXAMPLE BIAS CALENDAR
**Computation**: Group data by weekday, compute mean daily return  
**Output Format**:
```
Day      Avg Return (%)
Monday   0.15
Tuesday  -0.08
...
```
**Visualization**: Heatmap with colors: Green (positive), Red (negative), Yellow (neutral)

## EXAMPLE DASHBOARD LAYOUT
```
┌─────────────────────────────────────────┐
│  [BTC ▼]  Trading Dashboard            │
├──────────┬──────────────────────────────┤
│          │                              │
│  Bias    │     Main Candlestick Chart   │
│  Calendar│     (with trade markers)     │
│          │                              │
├──────────┴──────────────────────────────┤
│  Performance Statistics Table           │
│  Sharpe: 1.5 | Win Rate: 65% | ...     │
└─────────────────────────────────────────┘
```

## STEP-BY-STEP REQUIREMENTS

### Step 1: Data Loading
- Locate CSV files for BTC, ETH, SOL, XRP
- Parse semicolon-separated format
- Merge year files per symbol
- Return DataFrame with DatetimeIndex

### Step 2: Backtesting Setup
- Convert DataFrame to backtesting.py format
- Create Strategy class
- Run backtest
- Extract results

### Step 3: Bias Calculation
- Group by weekday
- Compute average returns
- Create visualization data

### Step 4: Dashboard Generation
- Create Plotly figure with subplots
- Add candlestick chart
- Add bias calendar
- Add performance table
- Save as HTML

## EXPECTED OUTPUTS
1. `trading_dashboard.html` - Opens in browser, shows interactive chart
2. Console output with performance metrics
3. No errors during execution

## SUCCESS INDICATORS
✅ All CSV files load without errors  
✅ Backtest completes successfully  
✅ Dashboard HTML file is created  
✅ Chart displays correctly in browser  
✅ Bias calendar shows weekday patterns  
✅ Performance stats are visible
```

#### CANDIDATE D: Multi-Step Reasoning

```
# Trading Dashboard Generator: Step-by-Step Implementation Guide

## PHASE 1: UNDERSTAND THE REQUIREMENTS
**Question**: What are we building?  
**Answer**: A Python system that loads CSV data, runs backtests, computes daily bias, and creates a dashboard.

**Question**: What is the input?  
**Answer**: CSV files in `crypto csv data/` with minute-level OHLCV data for BTC, ETH, SOL, XRP.

**Question**: What is the output?  
**Answer**: An interactive HTML dashboard with charts, bias calendar, and performance stats.

## PHASE 2: DATA LOADING (REASONING CHAIN)
**Step 2.1**: Identify file locations
- Reasoning: Files are in subdirectories like `BTCUSDT data/`, `ETHUSDT data/`, etc.
- Action: Scan directory structure to find all CSV files

**Step 2.2**: Parse file format
- Reasoning: Files use semicolon delimiter, format is `YYYYMMDD HHMMSS;O;H;L;C;V`
- Action: Use pandas.read_csv() with delimiter=';' and parse_dates

**Step 2.3**: Combine multiple files
- Reasoning: Each symbol has multiple year files that need merging
- Action: Read all files per symbol, concatenate, sort by datetime

**Step 2.4**: Validate data structure
- Reasoning: backtesting.py requires specific column names and DatetimeIndex
- Action: Rename columns to ['Open', 'High', 'Low', 'Close', 'Volume'], set index

## PHASE 3: BACKTESTING SETUP (REASONING CHAIN)
**Step 3.1**: Install/import library
- Reasoning: Need backtesting package for strategy execution
- Action: Import `Backtest` and `Strategy` from backtesting

**Step 3.2**: Define strategy class
- Reasoning: Must inherit from Strategy, implement init() and next() methods
- Action: Create class extending Strategy, define entry/exit logic

**Step 3.3**: Prepare data
- Reasoning: backtesting.py expects DataFrame with OHLCV columns and DatetimeIndex
- Action: Ensure DataFrame matches expected format

**Step 3.4**: Execute backtest
- Reasoning: Run simulation to generate trade history and performance metrics
- Action: Call bt.run() and capture results

## PHASE 4: BIAS CALENDAR (REASONING CHAIN)
**Step 4.1**: Extract weekday information
- Reasoning: Need to group data by day of week
- Action: Use pandas DatetimeIndex.day_name() or dayofweek

**Step 4.2**: Calculate daily returns
- Reasoning: Bias is measured as average return per weekday
- Action: Compute pct_change() grouped by weekday, then mean()

**Step 4.3**: Create visualization data
- Reasoning: Heatmap needs structured data (weekdays × values)
- Action: Organize results into DataFrame or array format

**Step 4.4**: Apply color mapping
- Reasoning: Visual representation requires color coding
- Action: Map values to colors: Green (>0.5%), Yellow (-0.5% to 0.5%), Red (<-0.5%)

## PHASE 5: DASHBOARD CREATION (REASONING CHAIN)
**Step 5.1**: Choose visualization library
- Reasoning: Plotly provides interactive HTML output
- Action: Import plotly.graph_objects and plotly.subplots

**Step 5.2**: Design layout structure
- Reasoning: Need multiple panels: chart, calendar, stats
- Action: Use make_subplots() to create grid layout

**Step 5.3**: Add candlestick chart
- Reasoning: Main visualization shows price action
- Action: Use go.Candlestick() with OHLCV data

**Step 5.4**: Add bias calendar
- Reasoning: Adjacent panel shows daily bias
- Action: Use go.Heatmap() or go.Table() for calendar view

**Step 5.5**: Add performance statistics
- Reasoning: Dashboard needs metrics display
- Action: Extract from backtest results, display as table or text

**Step 5.6**: Save output
- Reasoning: Need shareable HTML file
- Action: Use fig.write_html('trading_dashboard.html')

## PHASE 6: INTEGRATION (REASONING CHAIN)
**Step 6.1**: Create main script
- Reasoning: Need orchestration to run all components in sequence
- Action: Write main.py that calls: load → backtest → bias → dashboard

**Step 6.2**: Handle errors
- Reasoning: Real-world execution may encounter issues
- Action: Add try-except blocks for file I/O, data processing, visualization

**Step 6.3**: Add dependencies
- Reasoning: Others need to install required packages
- Action: Create requirements.txt with package names and versions

## FINAL CHECKLIST
- [ ] Data loads correctly from CSV files
- [ ] DataFrame has correct structure for backtesting.py
- [ ] Strategy class executes without errors
- [ ] Bias calendar is computed accurately
- [ ] Dashboard HTML file is generated
- [ ] Dashboard opens and displays correctly in browser
- [ ] All components are integrated in main script
- [ ] Error handling covers common failure modes
```

---

### PHASE 2: ASSESS (Evaluation Scores)

#### Evaluation Criteria (0-10 scale):
- **Clarity**: Instructions are clear and unambiguous
- **Completeness**: Covers all edge cases and requirements
- **Precision**: Specific output format and technical details
- **Robustness**: Handles variations and error cases well
- **Efficiency**: Concise but thorough (not unnecessarily verbose)

#### Evaluation Table:

| Candidate | Clarity | Complete | Precision | Robust | Efficiency | Composite |
|-----------|---------|----------|-----------|--------|------------|-----------|
| Original  | 7.0     | 8.0      | 8.0       | 6.0    | 5.0        | 6.8       |
| A         | 9.0     | 9.5      | 9.5       | 8.5    | 7.0        | 8.7       |
| B         | 8.5     | 7.5      | 7.0       | 7.0    | 8.5        | 7.7       |
| C         | 9.5     | 8.5      | 8.0       | 7.5    | 7.5        | 8.2       |
| D         | 8.0     | 9.0      | 8.5       | 8.0    | 6.0        | 7.9       |

**Scoring Rationale**:
- **Original**: Good technical detail but verbose, lacks clear structure, mixes data generation with loading
- **A (Constraint Enhancement)**: Excellent clarity and precision, very comprehensive, addresses actual CSV format
- **B (Rephrasing)**: Clear and concise, but less specific about file formats and edge cases
- **C (Example-Guided)**: Very clear with examples, good balance, could be more specific on error handling
- **D (Multi-Step)**: Comprehensive reasoning, but verbose, good for understanding but less efficient

### PHASE 3: SELECT TOP 3 (UCB Scoring)

**Iteration 1, Evaluations = 1 for all candidates**

UCB Formula: score + 1.5 × √(log(iteration) / evaluations)

| Candidate | Score | UCB Value | Rank |
|-----------|-------|-----------|------|
| A         | 8.7   | 8.7 + 0 = 8.7 | 1 |
| C         | 8.2   | 8.2 + 0 = 8.2 | 2 |
| D         | 7.9   | 7.9 + 0 = 7.9 | 3 |
| B         | 7.7   | 7.7 + 0 = 7.7 | 4 |
| Original  | 6.8   | 6.8 + 0 = 6.8 | 5 |

**Top 3 for Refinement**: A, C, D

### PHASE 4: REFINE (Iteration 1)

#### Candidate A Refinement

**Weaknesses Identified**:
1. Very long and detailed - might overwhelm
2. Could benefit from a quick-start summary
3. Some redundancy in explanations
4. Missing quick visual reference for expected outputs

**Refined Prompt (A1)**:

```
# Trading Dashboard Generator: Python Project

## QUICK SUMMARY
Create a Python project that loads CSV files from `crypto csv data/`, runs backtesting.py strategies, computes daily bias calendars, and generates an interactive Plotly dashboard.

## CORE REQUIREMENTS

### 1. DATA LOADING
- **Input**: CSV files in `crypto csv data/[SYMBOL]USDT data/` directories
- **Format**: Semicolon-delimited (`YYYYMMDD HHMMSS;Open;High;Low;Close;Volume`)
- **Symbols**: BTC, ETH, SOL, XRP
- **Processing**: Parse, merge year files per symbol, create DataFrame with DatetimeIndex
- **Output**: DataFrame with columns ['Open', 'High', 'Low', 'Close', 'Volume'] and DatetimeIndex
- **Edge Cases**: Handle missing files, skip corrupted lines, ensure chronological order

### 2. BACKTESTING.PY INTEGRATION
- Use `backtesting` package (pip install backtesting)
- Strategy class must inherit from `backtesting.Strategy`
- Convert DataFrame to backtesting.py OHLCV format
- Execute strategy without errors
- Extract performance metrics from results

### 3. DAILY BIAS CALENDAR
- Compute average daily return grouped by weekday (Monday=0 to Sunday=6)
- Visualize as heatmap: Green (>0.5%), Yellow (-0.5% to 0.5%), Red (<-0.5%)
- Display in separate panel adjacent to main chart (left side)

### 4. INTERACTIVE DASHBOARD
- **Framework**: Plotly (plotly.graph_objects, plotly.subplots)
- **Layout**:
  - Top: Symbol selector (BTC, ETH, SOL, XRP)
  - Left: Daily bias calendar heatmap
  - Center: Main candlestick chart (1-minute data) with trade markers
  - Bottom: Performance statistics table (Sharpe, Win Rate, Max Drawdown, Total Return, Trades)
- **Output**: HTML file (`trading_dashboard.html`) that opens in browser

### 5. CODE STRUCTURE
- Modular files: `load_data.py`, `strategy.py`, `bias_calendar.py`, `dashboard.py`, `main.py`
- Include `requirements.txt` with dependencies
- Add error handling (try-except blocks)
- Include docstrings

## EXPECTED OUTPUTS
1. Python scripts (modular structure)
2. `requirements.txt` (dependencies)
3. `trading_dashboard.html` (interactive dashboard)

## SUCCESS CRITERIA
- ✅ All 4 symbols load successfully
- ✅ Backtesting.py executes without errors
- ✅ Daily bias calendar is computed and displayed
- ✅ Dashboard HTML generated and opens correctly
- ✅ Layout matches sketch (chart center, calendar left, stats bottom)

## TECHNICAL NOTES
- CSV delimiter: semicolon (`;`)
- Date format: `YYYYMMDD HHMMSS`
- Symbol folders: `BTCUSDT data`, `ETHUSDT data`, `SOLUSDT data`, `XRPUSDT data`
- File naming: `[SYMBOL]USDT_YYYY_minute.Last.txt`
```

#### Candidate C Refinement

**Weaknesses Identified**:
1. Examples are helpful but could be more specific about CSV format
2. Missing explicit error handling requirements
3. Could use more detail on dashboard layout specifications
4. Step-by-step section is good but could reference actual file structure

**Refined Prompt (C1)**:

```
# Trading Dashboard Generator with Examples

## QUICK OVERVIEW
Build a Python project that processes cryptocurrency CSV data, runs backtests, computes daily bias, and creates an interactive dashboard.

## EXAMPLE: FILE STRUCTURE
```
project/
├── load_data.py          # Parses CSV files (semicolon-delimited)
├── strategy.py           # Defines backtesting strategy class
├── compute_bias.py       # Calculates daily bias by weekday
├── create_dashboard.py   # Generates Plotly dashboard
├── main.py              # Orchestrates: load → backtest → bias → dashboard
└── requirements.txt     # Dependencies: backtesting, pandas, plotly, numpy
```

## EXAMPLE: INPUT DATA FORMAT
**CSV File**: `crypto csv data/BTCUSDT data/BTCUSDT_2024_minute.Last.txt`  
**Sample Line**: `20240101 000000;42283.58;42298.62;42261.02;42298.61;35.92724`  
**Format**: `YYYYMMDD HHMMSS;Open;High;Low;Close;Volume` (semicolon-separated)

**Parsed DataFrame**:
```
DatetimeIndex           Open     High      Low     Close    Volume
2024-01-01 00:00:00  42283.58  42298.62  42261.02  42298.61  35.92724
```

## EXAMPLE: STRATEGY STRUCTURE
```python
from backtesting import Backtest, Strategy
import pandas as pd

class SimpleStrategy(Strategy):
    def init(self):
        # Initialize indicators
        pass
    
    def next(self):
        # Trading logic
        if condition:
            self.buy()
        elif condition:
            self.sell()

# Usage
bt = Backtest(data, SimpleStrategy, cash=10000)
results = bt.run()
print(f"Sharpe Ratio: {results['Sharpe Ratio']:.2f}")
print(f"Win Rate: {results['Win Rate [%]']:.2f}%")
```

## EXAMPLE: BIAS CALENDAR OUTPUT
**Computation**: Group by weekday, compute mean daily return  
**Result**:
```
Day      Avg Return (%)
Monday   0.15
Tuesday  -0.08
Wednesday 0.22
Thursday  0.05
Friday    0.12
Saturday  -0.03
Sunday    0.01
```
**Visualization**: Plotly heatmap with color coding (Green/Yellow/Red)

## EXAMPLE: DASHBOARD LAYOUT
```
┌─────────────────────────────────────────────┐
│  [BTC ▼]  Trading Dashboard                 │
├─────────────┬───────────────────────────────┤
│             │                               │
│  Daily Bias │     Main Candlestick Chart    │
│  Calendar   │     (1-minute data)           │
│  (Heatmap)  │     + Trade markers           │
│             │                               │
├─────────────┴───────────────────────────────┤
│  Performance Statistics                      │
│  Sharpe: 1.5 | Win Rate: 65% | Drawdown: -5%│
│  Total Return: 25% | Trades: 150            │
└─────────────────────────────────────────────┘
```

## IMPLEMENTATION STEPS

### Step 1: Load CSV Data
- Locate files: `crypto csv data/[SYMBOL]USDT data/`
- Parse semicolon-delimited format
- Merge year files per symbol (BTC, ETH, SOL, XRP)
- Create DataFrame with DatetimeIndex

### Step 2: Setup Backtesting
- Install: `pip install backtesting pandas pandas_ta`
- Create Strategy class extending `backtesting.Strategy`
- Convert DataFrame to backtesting.py format
- Run backtest and extract results

### Step 3: Compute Daily Bias
- Group data by weekday
- Calculate mean daily return per weekday
- Prepare visualization data

### Step 4: Create Dashboard
- Use Plotly (plotly.graph_objects, plotly.subplots)
- Create layout: chart (center), calendar (left), stats (bottom)
- Add candlestick chart with trade markers
- Add bias calendar heatmap
- Add performance statistics table
- Save as HTML

### Step 5: Error Handling
- Try-except for file I/O errors
- Validate DataFrame structure before backtesting
- Handle missing files gracefully
- Check dashboard generation success

## EXPECTED OUTPUTS
1. `trading_dashboard.html` - Interactive dashboard (opens in browser)
2. Console output with performance metrics
3. No execution errors

## SUCCESS INDICATORS
✅ CSV files load without errors  
✅ Backtest completes successfully  
✅ Bias calendar shows weekday patterns  
✅ Dashboard HTML opens and displays correctly  
✅ Performance stats are visible in table
```

#### Candidate D Refinement

**Weaknesses Identified**:
1. Too verbose - reasoning chains are helpful but make prompt long
2. Could combine reasoning with action steps more efficiently
3. Missing specific examples of data format
4. Could use a summary section at the top

**Refined Prompt (D1)**:

```
# Trading Dashboard Generator: Step-by-Step Guide

## OBJECTIVE
Build a Python system that: loads CSV data → runs backtests → computes daily bias → creates dashboard.

## OVERVIEW: REASONING FLOW
1. **Data Loading**: Parse semicolon-delimited CSV files, merge per symbol, create DataFrame
2. **Backtesting**: Setup backtesting.py strategy, execute, extract results
3. **Bias Calendar**: Group by weekday, compute average returns, prepare visualization
4. **Dashboard**: Create Plotly layout, add charts and tables, save HTML

## STEP-BY-STEP IMPLEMENTATION

### PHASE 1: DATA LOADING
**Goal**: Convert CSV files to pandas DataFrame ready for backtesting

**Step 1.1 - Locate Files**
- Directory: `crypto csv data/[SYMBOL]USDT data/`
- Files: `[SYMBOL]USDT_YYYY_minute.Last.txt`
- Symbols: BTC, ETH, SOL, XRP

**Step 1.2 - Parse Format**
- Delimiter: semicolon (`;`)
- Columns: `YYYYMMDD HHMMSS;Open;High;Low;Close;Volume`
- Use: `pd.read_csv(file, delimiter=';', parse_dates=[0], ...)`

**Step 1.3 - Merge Files**
- Read all year files per symbol
- Concatenate DataFrames
- Sort by datetime
- Set datetime as index

**Step 1.4 - Validate Structure**
- Required columns: ['Open', 'High', 'Low', 'Close', 'Volume']
- Index must be DatetimeIndex
- Check for missing values

### PHASE 2: BACKTESTING SETUP
**Goal**: Execute strategy using backtesting.py

**Step 2.1 - Install Dependencies**
- `pip install backtesting pandas pandas_ta`

**Step 2.2 - Define Strategy**
```python
from backtesting import Backtest, Strategy

class MyStrategy(Strategy):
    def init(self):
        # Initialize indicators
        pass
    def next(self):
        # Entry/exit logic
        if condition: self.buy()
        elif condition: self.sell()
```

**Step 2.3 - Execute Backtest**
- Convert DataFrame to backtesting format
- Create Backtest instance
- Run: `results = bt.run()`
- Extract metrics: Sharpe Ratio, Win Rate, Drawdown, etc.

### PHASE 3: BIAS CALENDAR
**Goal**: Compute and visualize daily bias by weekday

**Step 3.1 - Compute Returns**
- Calculate daily returns: `df['Close'].pct_change()`
- Group by weekday: `df.groupby(df.index.day_name())`
- Compute mean: `.mean()`

**Step 3.2 - Prepare Visualization**
- Organize as DataFrame or array
- Map to colors: Green (>0.5%), Yellow (-0.5% to 0.5%), Red (<-0.5%)

**Step 3.3 - Add to Dashboard**
- Create Plotly heatmap or table
- Position in left panel

### PHASE 4: DASHBOARD CREATION
**Goal**: Generate interactive HTML dashboard

**Step 4.1 - Setup Plotly**
```python
from plotly.subplots import make_subplots
import plotly.graph_objects as go
fig = make_subplots(rows=2, cols=2, ...)
```

**Step 4.2 - Add Candlestick Chart**
- Use `go.Candlestick()` with OHLCV data
- Add trade markers (entry/exit points)
- Position in center/main panel

**Step 4.3 - Add Bias Calendar**
- Use `go.Heatmap()` or `go.Table()`
- Position in left panel

**Step 4.4 - Add Performance Stats**
- Extract from backtest results
- Display as table: Sharpe, Win Rate, Drawdown, Return, Trades
- Position in bottom panel

**Step 4.5 - Save Output**
- `fig.write_html('trading_dashboard.html')`
- Verify file opens in browser

### PHASE 5: INTEGRATION
**Goal**: Combine all components in main script

**Step 5.1 - Create Main Script**
- Orchestrate: load_data() → backtest() → compute_bias() → create_dashboard()
- Handle errors with try-except

**Step 5.2 - Add Requirements**
- Create `requirements.txt`
- Include: backtesting, pandas, plotly, numpy

## SUCCESS CHECKLIST
- [ ] All CSV files load correctly
- [ ] DataFrame structure matches backtesting.py requirements
- [ ] Strategy executes without errors
- [ ] Bias calendar computed accurately
- [ ] Dashboard HTML generated and opens correctly
- [ ] All components integrated in main script
- [ ] Error handling covers common failure modes
```

---

### ITERATION 1: REFINED EVALUATION

#### Evaluation Table (Refined Candidates):

| Candidate | Clarity | Complete | Precision | Robust | Efficiency | Composite |
|-----------|---------|----------|-----------|--------|------------|-----------|
| A1        | 9.5     | 9.5      | 9.5       | 9.0    | 8.5        | 9.2       |
| C1        | 9.5     | 9.0      | 8.5       | 8.5    | 8.5        | 8.8       |
| D1        | 9.0     | 9.0      | 8.5       | 8.5    | 7.5        | 8.5       |
| A (orig)  | 9.0     | 9.5      | 9.5       | 8.5    | 7.0        | 8.7       |

**Iteration 1 Results**:
- **Best Score**: A1 (9.2) - improved from A (8.7)
- **Improvement**: +5.7%
- **Top 2 for Iteration 2**: A1, C1

---

## ITERATION 2: FURTHER REFINEMENT

### PHASE 4: REFINE (Iteration 2)

#### Candidate A1 Refinement (A2)

**Weaknesses Identified**:
1. Could add a brief code snippet example
2. Missing explicit note about handling multiple year files
3. Could specify exact column order for backtesting.py

**Refined Prompt (A2)**:

```
# Trading Dashboard Generator: Python Project

## QUICK SUMMARY
Create a Python project that loads CSV files from `crypto csv data/`, runs backtesting.py strategies, computes daily bias calendars, and generates an interactive Plotly dashboard.

## CORE REQUIREMENTS

### 1. DATA LOADING
**Input Format**:
- Directory structure: `crypto csv data/[SYMBOL]USDT data/`
- Files: `[SYMBOL]USDT_YYYY_minute.Last.txt` (e.g., `BTCUSDT_2024_minute.Last.txt`)
- Delimiter: semicolon (`;`)
- Format: `YYYYMMDD HHMMSS;Open;High;Low;Close;Volume`
- Example line: `20240101 000000;42283.58;42298.62;42261.02;42298.61;35.92724`

**Processing**:
- Parse all year files per symbol (BTC, ETH, SOL, XRP)
- Merge into single DataFrame per symbol
- Convert first column to DatetimeIndex
- Ensure chronological ordering
- Column names: ['Open', 'High', 'Low', 'Close', 'Volume'] (exact order for backtesting.py)

**Code Example**:
```python
import pandas as pd
import glob

def load_symbol_data(symbol):
    files = glob.glob(f'crypto csv data/{symbol}USDT data/{symbol}USDT_*_minute.Last.txt')
    dfs = [pd.read_csv(f, delimiter=';', header=None, 
                       names=['Datetime', 'Open', 'High', 'Low', 'Close', 'Volume'],
                       parse_dates=['Datetime']) for f in files]
    df = pd.concat(dfs).sort_values('Datetime').set_index('Datetime')
    return df[['Open', 'High', 'Low', 'Close', 'Volume']]
```

**Edge Cases**: Handle missing files, skip corrupted lines, validate column count

### 2. BACKTESTING.PY INTEGRATION
- Install: `pip install backtesting pandas pandas_ta`
- Strategy class must inherit from `backtesting.Strategy`
- DataFrame format: DatetimeIndex + columns ['Open', 'High', 'Low', 'Close', 'Volume']
- Extract metrics: `results['Sharpe Ratio']`, `results['Win Rate [%]']`, `results['Max. Drawdown [%]']`, etc.
- Error handling: Catch backtesting errors, validate data before execution

### 3. DAILY BIAS CALENDAR
**Computation**:
- Group by weekday: `df.groupby(df.index.day_name())`
- Calculate mean daily return: `.pct_change().mean()`
- Result: average return per weekday (Monday through Sunday)

**Visualization**:
- Plotly heatmap or table
- Color coding: Green (>0.5%), Yellow (-0.5% to 0.5%), Red (<-0.5%)
- Display in left panel of dashboard
- Interactive tooltips showing exact values

### 4. INTERACTIVE DASHBOARD
**Framework**: Plotly (plotly.graph_objects, plotly.subplots)

**Layout Structure** (match sketch):
```
┌─────────────────────────────────────────────┐
│  [BTC ▼]  Trading Dashboard                 │
├─────────────┬───────────────────────────────┤
│             │                               │
│  Daily Bias │     Main Candlestick Chart    │
│  Calendar   │     (1-minute resolution)     │
│  (Heatmap)  │     + Entry/Exit markers      │
│             │                               │
├─────────────┴───────────────────────────────┤
│  Performance Statistics Table                │
│  Sharpe Ratio | Win Rate | Max Drawdown | ...│
└─────────────────────────────────────────────┘
```

**Components**:
- Top: Symbol selector dropdown (BTC, ETH, SOL, XRP)
- Left: Daily bias calendar heatmap
- Center: Candlestick chart with trade markers
- Bottom: Performance statistics table

**Output**: Save as `trading_dashboard.html`, verify it opens in browser

### 5. CODE STRUCTURE
**Files**:
- `load_data.py`: CSV parsing and DataFrame creation
- `strategy.py`: Backtesting strategy class definition
- `bias_calendar.py`: Daily bias computation and visualization data
- `dashboard.py`: Plotly dashboard generation
- `main.py`: Orchestration (load → backtest → bias → dashboard)

**Requirements**:
- `requirements.txt` with dependencies and versions
- Error handling (try-except blocks)
- Docstrings for functions and classes

## SUCCESS CRITERIA
- ✅ All 4 symbols (BTC, ETH, SOL, XRP) load successfully
- ✅ Backtesting.py executes without errors
- ✅ Daily bias calendar computed and displayed
- ✅ Dashboard HTML generated and opens correctly
- ✅ Layout matches sketch (chart center, calendar left, stats bottom)
- ✅ Performance statistics visible: Sharpe Ratio, Win Rate, Max Drawdown, Total Return, Number of Trades

## TECHNICAL NOTES
- CSV delimiter: semicolon (`;`) - NOT comma
- Date format: `YYYYMMDD HHMMSS` (no dashes or colons in date part)
- Symbol folders: `BTCUSDT data`, `ETHUSDT data`, `SOLUSDT data`, `XRPUSDT data`
- File naming pattern: `[SYMBOL]USDT_YYYY_minute.Last.txt`
- backtesting.py requires exact column order: Open, High, Low, Close, Volume
```

#### Candidate C1 Refinement (C2)

**Weaknesses Identified**:
1. Examples are good but could show actual CSV parsing code
2. Could specify exact backtesting.py result extraction
3. Missing explicit note about column order

**Refined Prompt (C2)**:

```
# Trading Dashboard Generator with Examples

## OVERVIEW
Build a Python project that processes cryptocurrency CSV data, runs backtests, computes daily bias, and creates an interactive dashboard.

## EXAMPLE: PROJECT STRUCTURE
```
project/
├── load_data.py          # Parses semicolon-delimited CSV files
├── strategy.py           # backtesting.Strategy subclass
├── compute_bias.py       # Daily bias by weekday
├── create_dashboard.py   # Plotly dashboard generation
├── main.py              # Main orchestration script
└── requirements.txt     # backtesting, pandas, plotly, numpy
```

## EXAMPLE: INPUT DATA
**File Path**: `crypto csv data/BTCUSDT data/BTCUSDT_2024_minute.Last.txt`  
**Format**: Semicolon-delimited, `YYYYMMDD HHMMSS;Open;High;Low;Close;Volume`  
**Sample Line**: `20240101 000000;42283.58;42298.62;42261.02;42298.61;35.92724`

**Parsing Code**:
```python
df = pd.read_csv(file, delimiter=';', header=None,
                 names=['Datetime', 'Open', 'High', 'Low', 'Close', 'Volume'],
                 parse_dates=['Datetime'])
df = df.set_index('Datetime')
# Ensure column order: ['Open', 'High', 'Low', 'Close', 'Volume']
```

**Result DataFrame**:
```
DatetimeIndex           Open     High      Low     Close    Volume
2024-01-01 00:00:00  42283.58  42298.62  42261.02  42298.61  35.92724
```

## EXAMPLE: STRATEGY & BACKTEST
```python
from backtesting import Backtest, Strategy

class MyStrategy(Strategy):
    def init(self):
        pass
    
    def next(self):
        if condition:
            self.buy()
        elif condition:
            self.sell()

bt = Backtest(df, MyStrategy, cash=10000)
results = bt.run()

# Extract metrics
sharpe = results['Sharpe Ratio']
win_rate = results['Win Rate [%]']
drawdown = results['Max. Drawdown [%]']
total_return = results['Return [%]']
num_trades = results['# Trades']
```

## EXAMPLE: BIAS CALENDAR
**Computation**:
```python
df['daily_return'] = df['Close'].pct_change()
bias = df.groupby(df.index.day_name())['daily_return'].mean()
```

**Output**:
```
Day          Avg Return (%)
Monday       0.15
Tuesday      -0.08
Wednesday    0.22
Thursday     0.05
Friday       0.12
Saturday     -0.03
Sunday       0.01
```

**Visualization**: Plotly heatmap with Green (>0.5%), Yellow (-0.5% to 0.5%), Red (<-0.5%)

## EXAMPLE: DASHBOARD LAYOUT
```
┌─────────────────────────────────────────────┐
│  [BTC ▼]  Trading Dashboard                 │
├─────────────┬───────────────────────────────┤
│  Daily Bias │     Candlestick Chart         │
│  Calendar   │     (1-minute data)           │
│  [Heatmap]  │     + Trade markers           │
│             │                               │
├─────────────┴───────────────────────────────┤
│  Performance: Sharpe 1.5 | Win 65% | DD -5% │
└─────────────────────────────────────────────┘
```

## IMPLEMENTATION STEPS

1. **Load Data**: Parse CSV files (semicolon delimiter), merge year files per symbol
2. **Backtest**: Create Strategy class, run backtest, extract results
3. **Bias**: Compute daily bias by weekday, prepare visualization data
4. **Dashboard**: Create Plotly layout, add charts/calendar/stats, save HTML
5. **Integrate**: Combine in main.py with error handling

## SUCCESS CHECKLIST
✅ CSV files load without errors  
✅ Backtest executes successfully  
✅ Bias calendar computed and displayed  
✅ Dashboard HTML opens correctly  
✅ Performance stats visible
```

---

### ITERATION 2: REFINED EVALUATION

| Candidate | Clarity | Complete | Precision | Robust | Efficiency | Composite |
|-----------|---------|----------|-----------|--------|------------|-----------|
| A2        | 9.5     | 9.5      | 9.8       | 9.0    | 8.5        | 9.26      |
| C2        | 9.5     | 9.0      | 9.0       | 8.5    | 8.5        | 8.9       |
| A1        | 9.5     | 9.5      | 9.5       | 9.0    | 8.5        | 9.2       |

**Iteration 2 Results**:
- **Best Score**: A2 (9.26) - improved from A1 (9.2)
- **Improvement**: +0.65%
- **Improvement from Original**: +36.2% (from 6.8 to 9.26)
- **Convergence**: Improvement < 1%, proceed to final

---

## FINAL OPTIMIZATION SUMMARY

### OPTIMIZATION PROGRESS

| Iteration | Best Score | Improvement | Best Prompt ID |
|-----------|------------|-------------|----------------|
| 0 (Base)  | 6.8        | —           | Original       |
| 1         | 9.2        | +35.3%      | A1             |
| 2         | 9.26       | +0.65%      | A2             |
| **FINAL** | **9.26**   | **+36.2%**  | **A2**         |

### KEY CHANGES MADE

1. **Structure**: Organized prompt into clear sections (Quick Summary, Core Requirements, Success Criteria)
2. **Specificity**: Added exact file format details (semicolon delimiter, date format, column order)
3. **Code Examples**: Included code snippets for CSV parsing
4. **Constraints**: Explicitly stated edge cases and error handling requirements
5. **Clarity**: Removed verbose explanations, kept essential technical details
6. **Precision**: Specified exact column names and order required by backtesting.py
7. **Completeness**: Added layout sketch and dashboard structure details

### PERFORMANCE IMPROVEMENT
**Baseline → Final: +36.2% improvement**

### CONFIDENCE SCORE
**Deploy Ready: ✅ YES**

---

## 🏆 WINNING PROMPT (A2)

```
# Trading Dashboard Generator: Python Project

## QUICK SUMMARY
Create a Python project that loads CSV files from `crypto csv data/`, runs backtesting.py strategies, computes daily bias calendars, and generates an interactive Plotly dashboard.

## CORE REQUIREMENTS

### 1. DATA LOADING
**Input Format**:
- Directory structure: `crypto csv data/[SYMBOL]USDT data/`
- Files: `[SYMBOL]USDT_YYYY_minute.Last.txt` (e.g., `BTCUSDT_2024_minute.Last.txt`)
- Delimiter: semicolon (`;`)
- Format: `YYYYMMDD HHMMSS;Open;High;Low;Close;Volume`
- Example line: `20240101 000000;42283.58;42298.62;42261.02;42298.61;35.92724`

**Processing**:
- Parse all year files per symbol (BTC, ETH, SOL, XRP)
- Merge into single DataFrame per symbol
- Convert first column to DatetimeIndex
- Ensure chronological ordering
- Column names: ['Open', 'High', 'Low', 'Close', 'Volume'] (exact order for backtesting.py)

**Code Example**:
```python
import pandas as pd
import glob

def load_symbol_data(symbol):
    files = glob.glob(f'crypto csv data/{symbol}USDT data/{symbol}USDT_*_minute.Last.txt')
    dfs = [pd.read_csv(f, delimiter=';', header=None, 
                       names=['Datetime', 'Open', 'High', 'Low', 'Close', 'Volume'],
                       parse_dates=['Datetime']) for f in files]
    df = pd.concat(dfs).sort_values('Datetime').set_index('Datetime')
    return df[['Open', 'High', 'Low', 'Close', 'Volume']]
```

**Edge Cases**: Handle missing files, skip corrupted lines, validate column count

### 2. BACKTESTING.PY INTEGRATION
- Install: `pip install backtesting pandas pandas_ta`
- Strategy class must inherit from `backtesting.Strategy`
- DataFrame format: DatetimeIndex + columns ['Open', 'High', 'Low', 'Close', 'Volume']
- Extract metrics: `results['Sharpe Ratio']`, `results['Win Rate [%]']`, `results['Max. Drawdown [%]']`, etc.
- Error handling: Catch backtesting errors, validate data before execution

### 3. DAILY BIAS CALENDAR
**Computation**:
- Group by weekday: `df.groupby(df.index.day_name())`
- Calculate mean daily return: `.pct_change().mean()`
- Result: average return per weekday (Monday through Sunday)

**Visualization**:
- Plotly heatmap or table
- Color coding: Green (>0.5%), Yellow (-0.5% to 0.5%), Red (<-0.5%)
- Display in left panel of dashboard
- Interactive tooltips showing exact values

### 4. INTERACTIVE DASHBOARD
**Framework**: Plotly (plotly.graph_objects, plotly.subplots)

**Layout Structure** (match sketch):
```
┌─────────────────────────────────────────────┐
│  [BTC ▼]  Trading Dashboard                 │
├─────────────┬───────────────────────────────┤
│             │                               │
│  Daily Bias │     Main Candlestick Chart    │
│  Calendar   │     (1-minute resolution)     │
│  (Heatmap)  │     + Entry/Exit markers      │
│             │                               │
├─────────────┴───────────────────────────────┤
│  Performance Statistics Table                │
│  Sharpe Ratio | Win Rate | Max Drawdown | ...│
└─────────────────────────────────────────────┘
```

**Components**:
- Top: Symbol selector dropdown (BTC, ETH, SOL, XRP)
- Left: Daily bias calendar heatmap
- Center: Candlestick chart with trade markers
- Bottom: Performance statistics table

**Output**: Save as `trading_dashboard.html`, verify it opens in browser

### 5. CODE STRUCTURE
**Files**:
- `load_data.py`: CSV parsing and DataFrame creation
- `strategy.py`: Backtesting strategy class definition
- `bias_calendar.py`: Daily bias computation and visualization data
- `dashboard.py`: Plotly dashboard generation
- `main.py`: Orchestration (load → backtest → bias → dashboard)

**Requirements**:
- `requirements.txt` with dependencies and versions
- Error handling (try-except blocks)
- Docstrings for functions and classes

## SUCCESS CRITERIA
- ✅ All 4 symbols (BTC, ETH, SOL, XRP) load successfully
- ✅ Backtesting.py executes without errors
- ✅ Daily bias calendar computed and displayed
- ✅ Dashboard HTML generated and opens correctly
- ✅ Layout matches sketch (chart center, calendar left, stats bottom)
- ✅ Performance statistics visible: Sharpe Ratio, Win Rate, Max Drawdown, Total Return, Number of Trades

## TECHNICAL NOTES
- CSV delimiter: semicolon (`;`) - NOT comma
- Date format: `YYYYMMDD HHMMSS` (no dashes or colons in date part)
- Symbol folders: `BTCUSDT data`, `ETHUSDT data`, `SOLUSDT data`, `XRPUSDT data`
- File naming pattern: `[SYMBOL]USDT_YYYY_minute.Last.txt`
- backtesting.py requires exact column order: Open, High, Low, Close, Volume
```