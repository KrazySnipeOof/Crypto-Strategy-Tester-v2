#!/bin/bash
echo "============================================================"
echo "Starting Dashboard Server on localhost:8000"
echo "============================================================"
echo ""
echo "Dashboard will be available at:"
echo "http://localhost:8000/trading_dashboard_BTC.html"
echo ""
echo "Press Ctrl+C to stop the server"
echo "============================================================"
echo ""
python3 -m http.server 8000 --bind localhost



