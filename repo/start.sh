#!/bin/bash

echo "========================================"
echo "城市内涝应急排水泵站调度系统"
echo "========================================"
echo ""

cd "$(dirname "$0")"

echo "[1/3] 检查Python环境..."
if ! command -v python3 &> /dev/null; then
    echo "错误: 未检测到Python3环境，请先安装Python 3.8+"
    exit 1
fi
echo "Python环境检测通过"
echo ""

echo "[2/3] 启动后端服务..."
cd backend
if [ ! -d "venv" ]; then
    echo "正在创建虚拟环境..."
    python3 -m venv venv
    source venv/bin/activate
    echo "正在安装依赖..."
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

echo "启动FastAPI服务 (端口: 8000)..."
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

echo ""
echo "[3/3] 启动前端服务..."
cd ../frontend
python3 -m http.server 8080 &
FRONTEND_PID=$!

echo ""
echo "========================================"
echo "服务启动完成！"
echo "后端API: http://localhost:8000"
echo "API文档: http://localhost:8000/docs"
echo "前端界面: http://localhost:8080"
echo "========================================"
echo ""
echo "后端PID: $BACKEND_PID"
echo "前端PID: $FRONTEND_PID"
echo ""
echo "按 Ctrl+C 停止服务"

trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait
