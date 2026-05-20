#!/bin/bash
cd "$(dirname "$0")"

echo "========================================"
echo "  因子选股平台 StockSelection 停止"
echo "========================================"
echo

# 通过 PID 文件停止
stop_by_pid() {
    local name=$1
    local pidfile=$2
    local port=$3

    if [ -f "$pidfile" ]; then
        local pid=$(cat "$pidfile")
        if kill -0 "$pid" 2>/dev/null; then
            echo "[$name] 停止进程（PID: $pid）..."
            kill "$pid" 2>/dev/null
        fi
        rm -f "$pidfile"
    fi

    # 兜底：通过端口查找并停止
    local port_pid=$(lsof -ti :$port 2>/dev/null)
    if [ -n "$port_pid" ]; then
        echo "[$name] 停止端口 $port 上的进程（PID: $port_pid）..."
        kill $port_pid 2>/dev/null
    fi
}

stop_by_pid "Python后端" ".backend.pid" 8000
stop_by_pid "前端" ".frontend.pid" 5173

echo
echo "========================================"
echo "  已停止所有服务"
echo "========================================"
