from typing import Dict, Optional, Union
import numpy as np
import io
from .dereverberation import DereverberationProcessor
from .transcriber import WhisperTranscriber
from .speaker_diarization import SpeakerDiarization


class AudioProcessor:
    def __init__(
        self,
        sample_rate: int = 16000,
        whisper_model: str = "base",
        language: str = "zh"
    ):
        self.dereverb = DereverberationProcessor(sample_rate=sample_rate)
        self.transcriber = WhisperTranscriber(model_size=whisper_model, language=language)
        self.diarizer = SpeakerDiarization()
        self.sample_rate = sample_rate

    def process_audio(
        self,
        audio_path: Optional[str] = None,
        audio_data: Optional[bytes] = None,
        apply_dereverberation: bool = True,
        enable_diarization: bool = True
    ) -> Dict:
        result = {
            "success": False,
            "error": None,
            "original_duration": 0,
            "processed_duration": 0,
            "dereverberation_applied": apply_dereverberation,
            "diarization_enabled": enable_diarization,
            "transcription": None,
            "diarization": None,
            "merged_transcript": None
        }

        try:
            import librosa
            if audio_data is not None:
                orig_audio, orig_sr = librosa.load(io.BytesIO(audio_data), sr=None, mono=True)
            elif audio_path is not None:
                orig_audio, orig_sr = librosa.load(audio_path, sr=None, mono=True)
            else:
                raise ValueError("Either audio_path or audio_data must be provided")

            result["original_duration"] = len(orig_audio) / orig_sr

            if apply_dereverberation:
                processed_audio, sr = self.dereverb.process_audio_array(orig_audio, orig_sr)
            else:
                processed_audio = orig_audio
                sr = orig_sr

            result["processed_duration"] = len(processed_audio) / sr

            transcript_result = self.transcriber.transcribe_array(processed_audio, sr)
            result["transcription"] = transcript_result

            if enable_diarization:
                diarization_result = self.diarizer.diarize_audio_array(processed_audio, sr)
                result["diarization"] = diarization_result

                if transcript_result and diarization_result:
                    merged = self.diarizer.merge_with_transcript(
                        diarization_result,
                        transcript_result["segments"]
                    )
                    result["merged_transcript"] = merged

            result["success"] = True

        except Exception as e:
            result["error"] = str(e)
            result["success"] = False

        return result

    def format_transcript_for_report(self, merged_transcript: list) -> str:
        if not merged_transcript:
            return ""

        lines = []
        current_speaker = None
        current_text = []

        for seg in merged_transcript:
            speaker = seg.get("speaker_role", "未知人员")
            text = seg.get("text", "").strip()

            if speaker != current_speaker:
                if current_speaker and current_text:
                    lines.append(f"**{current_speaker}**: {' '.join(current_text)}")
                current_speaker = speaker
                current_text = [text]
            else:
                current_text.append(text)

        if current_speaker and current_text:
            lines.append(f"**{current_speaker}**: {' '.join(current_text)}")

        return "\n\n".join(lines)
