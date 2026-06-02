# 城市内涝应急排水泵站调度系统

Urban Flood Control & Pump Station Dispatch System

## 项目概述

本系统是一个全栈应用，用于城市内涝应急排水会议的泵站调度纪要生成。系统整合了音频处理、语音识别、说话人分离、智能摘要和报告自动生成等功能。

## 功能特性

### 后端功能
- **音频去混响**: 使用 librosa 对机房混响严重的录音进行去混响处理
- **语音转写**: 使用 OpenAI Whisper 进行语音转文字
- **说话人识别**: 使用 pyannote.audio 区分值班员与现场人员
- **智能摘要**: 使用 OpenAI GPT 生成泵站启动序列和人员疏散建议
- **报告生成**: 自动生成 Markdown 格式的行动后报告
- **邮件发送**: 自动将报告发送至防汛办
- **传感器数据接口**: 整合雨量计和水位传感器数据

### 前端功能
- **监控大屏**: 实时展示降雨量、水位、泵站运行状态
- **会议处理**: 上传会议录音，一键处理生成纪要
- **报告管理**: 查看历史报告，下载或重新发送

## 技术栈

### 后端
- **框架**: FastAPI
- **音频处理**: librosa, soundfile
- **语音识别**: openai-whisper
- **说话人分离**: pyannote.audio
- **智能摘要**: OpenAI GPT-3.5/4
- **数据验证**: Pydantic

### 前端
- **UI框架**: Tailwind CSS
- **图表**: Chart.js
- **纯原生JavaScript**

## 项目结构

```
auto18/
├── backend/
│   ├── app/
│   │   ├── audio/
│   │   │   ├── __init__.py
│   │   │   ├── dereverberation.py    # 去混响处理
│   │   │   ├── transcriber.py         # Whisper转写
│   │   │   └── speaker_diarization.py # 说话人识别
│   │   ├── analysis/
│   │   │   ├── __init__.py
│   │   │   ├── summarizer.py          # OpenAI摘要
│   │   │   └── report_generator.py    # 报告生成
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py             # 数据模型
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   └── email_sender.py        # 邮件发送
│   │   ├── config.py                  # 配置管理
│   │   └── main.py                    # API入口
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── index.html                     # 主页面
│   └── app.js                         # 前端逻辑
├── start.bat                          # Windows启动脚本
└── start.sh                           # Linux/Mac启动脚本
```

## 快速开始

### 1. 环境准备

- Python 3.8+
- FFmpeg (Whisper 依赖)

### 2. 配置环境变量

复制 `backend/.env.example` 为 `backend/.env` 并填写：

```env
OPENAI_API_KEY=your_openai_api_key
PYANNOTE_AUTH_TOKEN=your_pyannote_auth_token
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=your_email@example.com
SMTP_PASSWORD=your_email_password
RECIPIENT_EMAIL=flood_control@example.com
```

### 3. 安装依赖

Windows:
```cmd
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Linux/Mac:
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. 启动服务

Windows:
```cmd
start.bat
```

Linux/Mac:
```bash
chmod +x start.sh
./start.sh
```

或手动启动：

```bash
# 终端1 - 后端
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000

# 终端2 - 前端
cd frontend
python3 -m http.server 8080
```

### 5. 访问系统

- 前端界面: http://localhost:8080
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

## API 接口

### 处理会议录音
```
POST /api/process-meeting
Content-Type: multipart/form-data

Parameters:
- audio_file: 音频文件 (WAV/MP3/M4A)
- apply_dereverberation: 是否启用去混响 (默认: true)
- enable_diarization: 是否启用说话人识别 (默认: true)
```

### 获取传感器数据
```
GET /api/sensor-data
```

### 获取会议列表
```
GET /api/meetings
```

### 获取会议详情
```
GET /api/meetings/{meeting_id}
```

### 发送报告邮件
```
POST /api/send-report/{meeting_id}
```

### 下载报告
```
GET /api/report/{meeting_id}/markdown
GET /api/report/{meeting_id}/html
```

## 音频处理流程

1. **去混响处理** (`dereverberation.py`)
   - 预加重滤波
   - 带通滤波 (100Hz-7000Hz)
   - 谱减法去噪
   - 倒谱域去混响
   - 维纳滤波

2. **语音转写** (`transcriber.py`)
   - 使用 Whisper 模型
   - 支持中英文
   - 带时间戳的分段转写

3. **说话人识别** (`speaker_diarization.py`)
   - 使用 pyannote/speaker-diarization-3.1
   - 区分值班员(SPEAKER_00)和现场人员(SPEAKER_01)
   - 与转写结果合并

## 报告生成流程

1. OpenAI GPT 分析转写内容
2. 生成结构化摘要：
   - 会议概况
   - 关键决策
   - 泵站启动序列（按优先级排序）
   - 人员疏散建议（分紧急程度）
   - 资源调配方案
   - 后续行动计划
   - 风险评估
   - 时间预测
3. 生成 Markdown 格式报告
4. 转换为 HTML 用于邮件发送
5. 自动发送至防汛办

## 注意事项

1. 首次运行会自动下载 Whisper 模型和 pyannote 模型，需要网络连接
2. 大音频文件处理时间较长，请耐心等待
3. 建议使用 16kHz 采样率的单声道音频以获得最佳效果
4. 如遇模型加载失败，系统会使用 Mock 数据继续运行（演示模式）

## License

MIT
