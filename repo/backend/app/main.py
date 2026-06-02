from fastapi import FastAPI, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Optional, Dict, List
from datetime import datetime
import uuid
import json

from app.audio import AudioProcessor
from app.analysis.summarizer import MeetingSummarizer
from app.analysis.report_generator import ReportGenerator
from app.utils.email_sender import EmailSender
from app.models.schemas import SensorData, ProcessResponse, SensorUpdate


app = FastAPI(
    title="城市内涝应急排水泵站调度系统",
    description="处理指挥中心录音，生成调度纪要和行动后报告",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

audio_processor = AudioProcessor(
    sample_rate=16000,
    whisper_model="base",
    language="zh"
)
summarizer = MeetingSummarizer()
report_generator = ReportGenerator()
email_sender = EmailSender()

active_connections: List[WebSocket] = []
sensor_data_store: Dict[str, SensorData] = {}
meeting_results: Dict[str, Dict] = {}


@app.get("/")
async def root():
    return {
        "name": "城市内涝应急排水泵站调度系统",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "POST /api/process-meeting": "处理会议录音并生成报告",
            "GET /api/sensor-data": "获取传感器数据",
            "POST /api/sensor-data": "更新传感器数据",
            "GET /api/meetings": "获取历史会议列表",
            "GET /api/meetings/{meeting_id}": "获取会议详情",
            "POST /api/send-report/{meeting_id}": "发送报告邮件",
            "GET /api/health": "健康检查"
        }
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.websocket("/ws/sensor-data")
async def websocket_sensor_data(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            sensor_update = SensorUpdate(**json.loads(data))
            
            await broadcast_sensor_update(sensor_update)
    except WebSocketDisconnect:
        active_connections.remove(websocket)


async def broadcast_sensor_update(update: SensorUpdate):
    message = {
        "type": "sensor_update",
        "data": update.dict(),
        "timestamp": datetime.now().isoformat()
    }
    for connection in active_connections:
        try:
            await connection.send_json(message)
        except:
            pass


@app.get("/api/sensor-data")
async def get_sensor_data():
    if not sensor_data_store:
        return {
            "timestamp": datetime.now().isoformat(),
            "rainfall_stations": [
                {"name": "城东雨量站", "value": 85.5, "status": "警戒"},
                {"name": "城西雨量站", "value": 120.3, "status": "严重"},
                {"name": "城南雨量站", "value": 45.2, "status": "正常"},
                {"name": "城北雨量站", "value": 68.7, "status": "警戒"}
            ],
            "water_level_stations": [
                {"name": "城东泵站", "value": 2.5, "warning_level": 2.0, "status": "超警戒"},
                {"name": "城西泵站", "value": 2.2, "warning_level": 2.0, "status": "超警戒"},
                {"name": "城南泵站", "value": 1.8, "warning_level": 2.0, "status": "正常"}
            ],
            "pumping_stations": [
                {"name": "城东泵站", "status": "运行中", "flow_rate": 200},
                {"name": "城西泵站", "status": "准备启动", "flow_rate": 0},
                {"name": "城南泵站", "status": "待命", "flow_rate": 0}
            ],
            "avg_rainfall": 79.9,
            "max_water_level": 2.5,
            "warning_level": 2.0
        }
    
    return list(sensor_data_store.values())[-1]


@app.post("/api/sensor-data")
async def update_sensor_data(data: SensorData):
    key = datetime.now().isoformat()
    sensor_data_store[key] = data
    
    await broadcast_sensor_update(
        SensorUpdate(
            station_name="system",
            station_type="system",
            value=0,
            status="updated"
        )
    )
    
    return {"success": True, "message": "传感器数据已更新"}


@app.post("/api/process-meeting", response_model=ProcessResponse)
async def process_meeting(
    audio_file: Optional[UploadFile] = File(None),
    apply_dereverberation: bool = True,
    enable_diarization: bool = True
):
    meeting_id = f"MEET-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    try:
        audio_data = None
        audio_filename = None
        
        if audio_file:
            audio_data = await audio_file.read()
            audio_filename = audio_file.filename
        
        processing_result = audio_processor.process_audio(
            audio_data=audio_data,
            apply_dereverberation=apply_dereverberation,
            enable_diarization=enable_diarization
        )
        
        if not processing_result["success"]:
            raise HTTPException(
                status_code=500,
                detail=f"音频处理失败: {processing_result.get('error', '未知错误')}"
            )
        
        transcript_text = processing_result.get("transcription", {}).get("text", "")
        merged_transcript = processing_result.get("merged_transcript", [])
        
        sensor_data = await get_sensor_data()
        
        summary = summarizer.summarize_meeting(
            transcript_text=transcript_text,
            sensor_data=sensor_data
        )
        
        meeting_data = {
            "transcription": processing_result.get("transcription"),
            "merged_transcript": merged_transcript
        }
        
        markdown_report = report_generator.generate_markdown_report(
            meeting_data=meeting_data,
            summary=summary,
            sensor_data=sensor_data,
            meeting_id=meeting_id
        )
        
        html_report = report_generator.markdown_to_html(markdown_report)
        
        meeting_results[meeting_id] = {
            "meeting_id": meeting_id,
            "audio_filename": audio_filename,
            "processing_result": processing_result,
            "summary": summary,
            "markdown_report": markdown_report,
            "html_report": html_report,
            "created_at": datetime.now().isoformat()
        }
        
        risk_level = summary.get("risk_assessment", {}).get("overall_level", "中")
        
        email_sent = email_sender.send_flood_report(
            meeting_id=meeting_id,
            markdown_content=markdown_report,
            html_content=html_report,
            risk_level=risk_level
        )
        
        transcript_preview = transcript_text[:200] + "..." if len(transcript_text) > 200 else transcript_text
        
        return ProcessResponse(
            success=True,
            message="会议处理完成",
            meeting_id=meeting_id,
            transcript_preview=transcript_preview,
            summary=summary,
            report_preview=markdown_report[:500] + "...",
            email_sent=email_sent
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/meetings")
async def list_meetings():
    meetings = []
    for meeting_id, data in meeting_results.items():
        meetings.append({
            "meeting_id": meeting_id,
            "audio_filename": data.get("audio_filename"),
            "created_at": data.get("created_at"),
            "risk_level": data.get("summary", {}).get("risk_assessment", {}).get("overall_level", "未知")
        })
    return {"count": len(meetings), "meetings": meetings}


@app.get("/api/meetings/{meeting_id}")
async def get_meeting(meeting_id: str):
    if meeting_id not in meeting_results:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    return meeting_results[meeting_id]


@app.post("/api/send-report/{meeting_id}")
async def send_report_email(meeting_id: str):
    if meeting_id not in meeting_results:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    meeting_data = meeting_results[meeting_id]
    summary = meeting_data.get("summary", {})
    risk_level = summary.get("risk_assessment", {}).get("overall_level", "中")
    
    success = email_sender.send_flood_report(
        meeting_id=meeting_id,
        markdown_content=meeting_data.get("markdown_report", ""),
        html_content=meeting_data.get("html_report"),
        risk_level=risk_level
    )
    
    return {
        "success": success,
        "message": "邮件发送成功" if success else "邮件发送失败",
        "meeting_id": meeting_id
    }


@app.get("/api/report/{meeting_id}/markdown")
async def get_report_markdown(meeting_id: str):
    if meeting_id not in meeting_results:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    return {
        "meeting_id": meeting_id,
        "markdown": meeting_results[meeting_id].get("markdown_report", "")
    }


@app.get("/api/report/{meeting_id}/html")
async def get_report_html(meeting_id: str):
    if meeting_id not in meeting_results:
        raise HTTPException(status_code=404, detail="会议不存在")
    
    return {
        "meeting_id": meeting_id,
        "html": meeting_results[meeting_id].get("html_report", "")
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
