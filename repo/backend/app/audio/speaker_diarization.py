from typing import List, Dict, Optional, Tuple
import numpy as np
import tempfile
import soundfile as sf
from app.config import settings


class SpeakerDiarization:
    def __init__(self, auth_token: Optional[str] = None):
        self.auth_token = auth_token or settings.pyannote_auth_token
        self.pipeline = None
        self._speaker_mapping = {
            "SPEAKER_00": "值班员",
            "SPEAKER_01": "现场人员"
        }

    def _load_pipeline(self):
        if self.pipeline is None and self.auth_token:
            try:
                from pyannote.audio import Pipeline
                self.pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=self.auth_token
                )
            except Exception as e:
                print(f"Warning: Failed to load pyannote pipeline: {e}")
                self.pipeline = None

    def _format_time(self, seconds: float) -> str:
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins:02d}:{secs:02d}"

    def diarize_audio_file(
        self, 
        audio_path: str,
        num_speakers: int = 2
    ) -> List[Dict]:
        self._load_pipeline()
        
        if self.pipeline is None:
            return self._mock_diarization(audio_path)

        try:
            diarization = self.pipeline(audio_path, num_speakers=num_speakers)
            
            segments = []
            for segment, _, speaker in diarization.itertracks(yield_label=True):
                segments.append({
                    "start": float(segment.start),
                    "end": float(segment.end),
                    "speaker": speaker,
                    "speaker_role": self._speaker_mapping.get(speaker, speaker),
                    "start_time": self._format_time(segment.start),
                    "end_time": self._format_time(segment.end),
                    "duration": float(segment.end - segment.start)
                })
            
            return segments
        except Exception as e:
            print(f"Diarization failed: {e}")
            return self._mock_diarization(audio_path)

    def diarize_audio_array(
        self, 
        audio: np.ndarray, 
        sample_rate: int,
        num_speakers: int = 2
    ) -> List[Dict]:
        self._load_pipeline()
        
        if self.pipeline is None:
            return self._mock_diarization_array(audio, sample_rate)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            sf.write(tmp.name, audio, sample_rate)
            return self.diarize_audio_file(tmp.name, num_speakers)

    def _mock_diarization(self, audio_path: str) -> List[Dict]:
        import librosa
        audio, sr = librosa.load(audio_path, sr=None)
        duration = len(audio) / sr
        
        segments = []
        current_time = 0.0
        segment_duration = 8.0
        
        while current_time < duration:
            end_time = min(current_time + segment_duration, duration)
            speaker_idx = int(current_time / segment_duration) % 2
            speaker = f"SPEAKER_0{speaker_idx}"
            
            segments.append({
                "start": current_time,
                "end": end_time,
                "speaker": speaker,
                "speaker_role": self._speaker_mapping.get(speaker, speaker),
                "start_time": self._format_time(current_time),
                "end_time": self._format_time(end_time),
                "duration": end_time - current_time
            })
            
            current_time = end_time
        
        return segments

    def _mock_diarization_array(self, audio: np.ndarray, sample_rate: int) -> List[Dict]:
        duration = len(audio) / sample_rate
        
        segments = []
        current_time = 0.0
        segment_duration = 8.0
        
        while current_time < duration:
            end_time = min(current_time + segment_duration, duration)
            speaker_idx = int(current_time / segment_duration) % 2
            speaker = f"SPEAKER_0{speaker_idx}"
            
            segments.append({
                "start": current_time,
                "end": end_time,
                "speaker": speaker,
                "speaker_role": self._speaker_mapping.get(speaker, speaker),
                "start_time": self._format_time(current_time),
                "end_time": self._format_time(end_time),
                "duration": end_time - current_time
            })
            
            current_time = end_time
        
        return segments

    def merge_with_transcript(
        self, 
        diarization_segments: List[Dict], 
        transcript_segments: List[Dict]
    ) -> List[Dict]:
        merged = []
        
        for trans_seg in transcript_segments:
            trans_start = trans_seg.get("start", 0)
            trans_end = trans_seg.get("end", 0)
            
            best_speaker = None
            max_overlap = 0
            
            for diar_seg in diarization_segments:
                overlap_start = max(trans_start, diar_seg["start"])
                overlap_end = min(trans_end, diar_seg["end"])
                overlap = max(0, overlap_end - overlap_start)
                
                if overlap > max_overlap:
                    max_overlap = overlap
                    best_speaker = diar_seg
            
            merged_seg = {
                **trans_seg,
                "speaker": best_speaker["speaker"] if best_speaker else "UNKNOWN",
                "speaker_role": best_speaker["speaker_role"] if best_speaker else "未知人员"
            }
            merged.append(merged_seg)
        
        return merged
