@echo off
cd /d "%~dp0..\backend"
call .venv\Scripts\activate.bat
echo [Backend] Starting uvicorn on port 8000...
uvicorn app.main:app --reload --port 8000
