@echo off
echo ============================================
echo  MailMind AI — Starting Backend Server
echo ============================================
echo.

REM Check if .env exists
if not exist ".env" (
    echo ERROR: .env file not found!
    echo Please copy .env.example to .env and fill in your API keys.
    echo.
    pause
    exit /b 1
)

REM Check if credentials folder exists
if not exist "credentials\credentials.json" (
    echo WARNING: credentials\credentials.json not found!
    echo Gmail OAuth will fail. Please download it from Google Cloud Console.
    echo.
)

REM Install dependencies if needed
echo Installing dependencies...
pip install -r requirements.txt -q

echo.
echo Starting FastAPI server on http://localhost:8000
echo Dashboard: http://localhost:8000/app
echo API Docs:  http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop.
echo.

cd backend
uvicorn app:app --reload --port 8000 --host 0.0.0.0

pause
