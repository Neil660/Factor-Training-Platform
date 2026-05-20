@echo off
chcp 65001 >nul
title StockSelection v4.0 - 启动中...

echo ========================================
echo   因子选股平台 StockSelection v4.0
echo ========================================
echo.

cd /d "%~dp0"

:: 检查Python依赖
if not exist "backend\.venv" (
    echo [!] 首次运行，正在创建Python虚拟环境...
    cd backend
    python -m venv .venv
    call .venv\Scripts\activate
    pip install -r requirements.txt
    cd ..
    echo.
)

:: 检查前端依赖
if not exist "node_modules" (
    echo [!] 首次运行，正在安装前端依赖...
    call pnpm install
    echo.
)

:: 检查端口占用
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    echo [!] 端口 8000 已被占用（PID: %%a），请先运行 stop.bat
    pause
    exit /b 1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do (
    echo [!] 端口 5173 已被占用（PID: %%a），请先运行 stop.bat
    pause
    exit /b 1
)

echo [1/2] 启动Python后端（端口 8000）...
start "StockSelection-Backend" cmd /k "cd /d %~dp0backend && .venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

echo [2/2] 启动前端服务（端口 5173）...
start "StockSelection-Frontend" cmd /k "cd /d %~dp0 && pnpm --filter @stock/client dev"

:: 等待服务就绪后打开浏览器
echo.
echo 等待服务就绪...
timeout /t 8 /nobreak >nul
start http://localhost:5173

echo.
echo ========================================
echo   启动完成！浏览器已打开
echo   前端: http://localhost:5173
echo   后端: http://localhost:8000
echo   API文档: http://localhost:8000/docs
echo   停止: 双击 stop.bat
echo ========================================
echo.
pause
