@echo off
chcp 65001 >nul
title StockSelection v4.0 - 停止中...

echo ========================================
echo   因子选股平台 StockSelection 停止
echo ========================================
echo.

setlocal enabledelayedexpansion
set "killed=0"

:: 停止后端（端口 8000）
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    echo [1/2] 停止Python后端（PID: %%a）...
    taskkill /F /PID %%a >nul 2>&1
    set "killed=1"
)
if "!killed!"=="0" echo [1/2] Python后端未运行，跳过

set "killed=0"

:: 停止前端（端口 5173）
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do (
    echo [2/2] 停止前端服务（PID: %%a）...
    taskkill /F /PID %%a >nul 2>&1
    set "killed=1"
)
if "!killed!"=="0" echo [2/2] 前端服务未运行，跳过

:: 关闭残留的 cmd 窗口
taskkill /FI "WINDOWTITLE eq StockSelection-Backend*" >nul 2>&1
taskkill /FI "WINDOWTITLE eq StockSelection-Frontend*" >nul 2>&1

echo.
echo ========================================
echo   已停止所有服务
echo ========================================
echo.
pause
