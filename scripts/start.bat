@echo off
REM Start script for the Code Review Agent on Windows

echo 🚀 Starting Code Review Agent...

REM Check if .env file exists
if not exist .env (
    echo ⚠️  .env file not found. Creating from template...
    copy env.example .env
    echo 📝 Please edit .env file with your configuration before running again.
    pause
    exit /b 1
)

echo 🔧 Checking dependencies...

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    pause
    exit /b 1
)

echo ✅ Python is available

echo 🔄 Installing dependencies...
pip install -r requirements.txt

echo 🧪 Running tests...
pytest tests/ -v

echo 🎯 Starting services...

echo 📋 Starting Celery worker...
start "Celery Worker" cmd /c "celery -A app.celery_app worker --loglevel=info"

REM Wait a moment for worker to start
timeout /t 3 /nobreak >nul

echo 🌐 Starting FastAPI application...
echo 📖 API Documentation will be available at: http://localhost:8000/docs
echo 🔍 Health check available at: http://localhost:8000/health

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
