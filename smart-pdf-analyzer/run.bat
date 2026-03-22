@echo off
echo Starting Smart PDF Analyzer...

echo Checking if Ollama is running...
curl -s http://localhost:11434/api/tags > nul
if %errorlevel% neq 0 (
    echo WARNING: Ollama does not seem to be running at http://localhost:11434
    echo Please start Ollama before continuing.
    pause
    exit /b
)

echo Starting FastAPI backend...
start cmd /k "echo Starting Backend && call conda activate myenv && uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

echo Waiting for backend to initialize...
timeout /t 5 /nobreak > nul

echo Starting Streamlit frontend...
start cmd /k "echo Starting Frontend && call conda activate myenv && streamlit run frontend/app.py --server.port 8501"

echo Application started!
