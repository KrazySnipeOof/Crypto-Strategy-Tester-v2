@echo off
echo Starting TradingView-Style Charting Tool...
echo.
echo Starting Backend API (port 8001)...
start "Charting Backend" cmd /k "python charting_backend.py"
timeout /t 3 /nobreak >nul
echo.
echo Starting Frontend Server (port 8000)...
start "Charting Frontend" cmd /k "python serve_charting_frontend.py"
echo.
echo Both servers are starting...
echo Backend: http://localhost:8001
echo Frontend: http://localhost:8000/charting_frontend.html
pause


