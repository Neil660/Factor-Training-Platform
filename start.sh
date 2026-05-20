#!/bin/bash
cd "$(dirname "$0")"

echo "========================================"
echo "  因子选股平台 StockSelection v4.0"
echo "========================================"
echo

# 检查Python虚拟环境
if [ ! -d "backend/.venv" ]; then
    echo "[!] 首次运行，正在创建Python虚拟环境..."
    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cd ..
    echo
fi

# 检查前端依赖
if [ ! -d "node_modules" ]; then
    echo "[!] 首次运行，正在安装前端依赖..."
    pnpm install
    echo
fi

# 检查端口占用
check_port() {
    if lsof -ti :$1 > /dev/null 2>&1; then
        echo "[!] 端口 $1 已被占用，请先运行 ./stop.sh"
        exit 1
    fi
}

check_port 8000
check_port 5173

echo "[1/2] 启动Python后端（端口 8000）..."
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
cd ..

echo "[2/2] 启动前端服务（端口 5173）..."
pnpm --filter @stock/client dev &
FRONTEND_PID=$!

# 保存 PID 用于停止
echo $BACKEND_PID > .backend.pid
echo $FRONTEND_PID > .frontend.pid

# 等待服务就绪后打开浏览器
sleep 8
if command -v open > /dev/null 2>&1; then
    open http://localhost:5173
elif command -v xdg-open > /dev/null 2>&1; then
    xdg-open http://localhost:5173
fi

echo
echo "========================================"
echo "  启动完成！"
echo "  前端: http://localhost:5173"
echo "  后端: http://localhost:8000"
echo "  API文档: http://localhost:8000/docs"
echo "  停止: ./stop.sh"
echo "========================================"

# 等待子进程
wait
