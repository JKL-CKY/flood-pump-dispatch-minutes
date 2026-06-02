@echo off
echo ========================================
echo 城市内涝应急排水泵站调度系统
echo ========================================
echo.

cd /d "%~dp0"

echo [1/3] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未检测到Python环境，请先安装Python 3.8+
    pause
    exit /b 1
)
echo Python环境检测通过
echo.

echo [2/3] 启动后端服务...
cd backend
if not exist venv (
    echo 正在创建虚拟环境...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo 正在安装依赖...
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

echo 启动FastAPI服务 (端口: 8000)...
start "后端服务" cmd /k "cd /d %~dp0backend && call venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

echo.
echo [3/3] 启动前端服务...
cd ..\frontend
start "前端服务" cmd /k "cd /d %~dp0frontend && python -m http.server 8080"

echo.
echo ========================================
echo 服务启动完成！
echo 后端API: http://localhost:8000
echo API文档: http://localhost:8000/docs
echo 前端界面: http://localhost:8080
echo ========================================
echo.
echo 按任意键退出...
pause >nul
