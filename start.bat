@echo off
echo ==============================================
echo    Starting PredictiStore AI Backend Engine
echo ==============================================
echo.
echo Stopping any old servers to ensure a clean start...
taskkill /F /IM python.exe /T >nul 2>&1

echo Starting FastAPI server on port 8001...
start python app.py

echo Waiting for server to initialize...
timeout /t 3 /nobreak >nul

echo Opening Dashboard in your web browser...
start http://localhost:8001

echo.
echo Server is running in the background window.
echo You can upload the "sample_dataset.csv" in the Data Hub now!
pause
