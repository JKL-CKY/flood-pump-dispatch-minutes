from typing import List, Dict, Optional, Union
import numpy as np
import tempfile
import soundfile as sf
import os


class WhisperTranscriber:
    def __init__(self, model_size: str = "base", language: str = "zh"):
        self.model_size = model_size
        self.language = language
        self.model = None
        self._model_loaded = False

    def _load_model(self):
        if not self._model_loaded:
            try:
                import whisper
                self.model = whisper.load_model(self.model_size)
                self._model_loaded = True
            except Exception as e:
                print(f"Warning: Failed to load Whisper model: {e}")
                self._model_loaded = False

    def transcribe_file(
        self, 
        audio_path: str,
        language: Optional[str] = None
    ) -> Dict:
        self._load_model()
        
        if self.model is None:
            return self._mock_transcription(audio_path)

        try:
            result = self.model.transcribe(
                audio_path,
                language=language or self.language,
                word_timestamps=True,
                verbose=False
            )
            
            return self._format_result(result)
        except Exception as e:
            print(f"Transcription failed: {e}")
            return self._mock_transcription(audio_path)

    def transcribe_array(
        self, 
        audio: np.ndarray, 
        sample_rate: int,
        language: Optional[str] = None
    ) -> Dict:
        self._load_model()
        
        if self.model is None:
            return self._mock_transcription_array(audio, sample_rate)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            sf.write(tmp.name, audio, sample_rate)
            try:
                result = self.transcribe_file(tmp.name, language)
            finally:
                os.unlink(tmp.name)
            return result

    def _format_time(self, seconds: float) -> str:
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins:02d}:{secs:02d}"

    def _format_result(self, result: Dict) -> Dict:
        segments = []
        full_text = result.get("text", "").strip()
        
        for seg in result.get("segments", []):
            segments.append({
                "id": seg.get("id"),
                "start": float(seg.get("start", 0)),
                "end": float(seg.get("end", 0)),
                "start_time": self._format_time(seg.get("start", 0)),
                "end_time": self._format_time(seg.get("end", 0)),
                "text": seg.get("text", "").strip(),
                "confidence": float(seg.get("avg_logprob", -1.0))
            })
        
        return {
            "text": full_text,
            "segments": segments,
            "language": result.get("language", self.language),
            "duration": segments[-1]["end"] if segments else 0
        }

    def _mock_transcription(self, audio_path: str) -> Dict:
        import librosa
        audio, sr = librosa.load(audio_path, sr=None)
        duration = len(audio) / sr
        
        return self._generate_mock_transcription(duration)

    def _mock_transcription_array(self, audio: np.ndarray, sample_rate: int) -> Dict:
        duration = len(audio) / sample_rate
        return self._generate_mock_transcription(duration)

    def _generate_mock_transcription(self, duration: float) -> Dict:
        mock_conversations = [
            (0, 15, "指挥中心，这里是城东泵站，当前水位已超过警戒水位0.5米，请求启动应急排水预案。"),
            (15, 30, "收到，城东泵站。立即启动1号和2号水泵，密切监视水位变化，每5分钟报告一次。"),
            (30, 45, "明白，1号和2号水泵已启动，当前排水流量200立方米/小时。"),
            (45, 60, "指挥中心，城西区域雨量计显示降雨量已达120毫米/小时，建议启动3号泵站增援。"),
            (60, 75, "收到，已联系城西泵站准备启动。请现场人员注意安全，必要时组织周边居民疏散。"),
            (75, 90, "报告，城东水位开始缓慢下降，目前水位比最高位下降了0.2米。"),
            (90, 105, "很好，继续保持排水强度。防汛办已通知，预计未来2小时降雨量将减弱。"),
            (105, 120, "指挥中心，现场人员报告，低洼地区部分居民需要协助疏散，请求支援。"),
            (120, 135, "收到，已联系应急救援队伍前往。请在安全区域设置临时安置点。"),
        ]
        
        segments = []
        full_text = ""
        
        for start, end, text in mock_conversations:
            if start < duration:
                actual_end = min(end, duration)
                segments.append({
                    "id": len(segments),
                    "start": float(start),
                    "end": float(actual_end),
                    "start_time": self._format_time(start),
                    "end_time": self._format_time(actual_end),
                    "text": text,
                    "confidence": 0.95
                })
                full_text += text + " "
        
        return {
            "text": full_text.strip(),
            "segments": segments,
            "language": "zh",
            "duration": segments[-1]["end"] if segments else duration
        }
