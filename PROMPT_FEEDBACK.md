# Prompt Optimization Feedback - Dashboard Improvements

## Feedback Date
Generated after initial dashboard implementation

## User Feedback

After testing the dark-themed dashboard, the following improvements were requested:

### 1. Remove Scrollable Chart
- **Issue**: Small scrollable chart takes up unnecessary space
- **Solution**: Remove the smaller scrollable chart component

### 2. Compact Statistics Table
- **Issue**: Statistics table takes too much vertical space
- **Solution**: Make stats more compact by reducing spacing between rows/columns
- **Constraint**: Do NOT reduce the number of metrics, only reduce spacing/separation
- **Goal**: Stats should be closer together, more efficient use of space

### 3. Loading Speed Indicator
- **Issue**: No visibility into dashboard performance
- **Solution**: Add a loading speed tracker in the bottom right corner
- **Display**: Show load time or processing speed metrics

### 4. Main Chart - Minute Data Display
- **Issue**: Chart should clearly display minute-level data for BTC
- **Solution**: Ensure main candlestick chart displays 1-minute resolution data
- **Default**: Show BTC data by default

### 5. Currency Selector
- **Issue**: Need ability to switch between different cryptocurrencies
- **Solution**: Add scrollable/dropdown selector to switch between currencies (BTC, ETH, SOL, XRP)
- **Location**: Top area of dashboard
- **Implementation**: Interactive selector that reloads data for selected currency

### 6. Timeframe Selector
- **Issue**: Need ability to view different timeframes
- **Solution**: Add scrollable/dropdown selector to switch between timeframes (1m, 5m, 15m, 1H, 4H, 1D)
- **Location**: Top area of dashboard, near currency selector
- **Implementation**: Interactive selector that resamples data for selected timeframe

### 7. Regime Indicator
- **Issue**: Need visual indicator for market regime
- **Solution**: Add a regime indicator component under the daily bias calendar
- **Location**: Bottom of left panel (under daily bias calendar)
- **Display**: Show current or predicted market regime (Trending, Ranging, Volatile, etc.)
- **Type**: Future regime indicator (predictive analysis)

## Updated Requirements Summary

**Layout Changes:**
- Remove: Small scrollable chart
- Compact: Statistics table (reduce spacing, keep all metrics)
- Add: Loading speed indicator (bottom right)
- Add: Currency selector (scrollable dropdown, top)
- Add: Timeframe selector (scrollable dropdown, top)
- Add: Regime indicator (below daily bias calendar, left panel)

**Data Display:**
- Main chart: 1-minute BTC data (default)
- Support: Multiple currencies via selector
- Support: Multiple timeframes via selector

**Technical Requirements:**
- Interactive selectors (Plotly dropdowns or HTML selects)
- Dynamic data reloading based on selections
- Regime detection/indicator algorithm
- Performance tracking (load time calculation)

## Implementation Priority

1. **High Priority:**
   - Remove scrollable chart
   - Compact statistics table
   - Main chart minute data display

2. **Medium Priority:**
   - Currency selector
   - Timeframe selector
   - Loading speed indicator

3. **Low Priority (but requested):**
   - Regime indicator

## Notes

- All existing metrics must be preserved (no reduction in metric count)
- Only spacing/separation should be reduced
- Dashboard should remain functional and readable
- Dark theme should be maintained



