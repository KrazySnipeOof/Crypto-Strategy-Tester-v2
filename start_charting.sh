#!/bin/bash

echo "Starting TradingView-Style Charting Tool..."
echo ""
echo "Starting Backend API (port 8001)..."
python charting_backend.py &
BACKEND_PID=$!

sleep 3

echo ""
echo "Starting Frontend Server (port 8000)..."
python serve_charting_frontend.py &
FRONTEND_PID=$!

echo ""
echo "Both servers are starting..."
echo "Backend: http://localhost:8001"
echo "Frontend: http://localhost:8000/charting_frontend.html"
echo ""
echo "Press Ctrl+C to stop both servers"

# Wait for user interrupt
trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait


