import numpy as np
import librosa
import soundfile as sf
from scipy.signal import wiener, butter, lfilter
from typing import Tuple, Optional
import io


class DereverberationProcessor:
    def __init__(self, sample_rate: int = 16000):
        self.sample_rate = sample_rate
        self.n_fft = 2048
        self.hop_length = 512
        self.win_length = 2048

    def _preemphasis(self, audio: np.ndarray, alpha: float = 0.97) -> np.ndarray:
        return np.append(audio[0], audio[1:] - alpha * audio[:-1])

    def _spectral_subtraction(
        self, 
        audio: np.ndarray, 
        noise_estimation_duration: float = 0.5
    ) -> np.ndarray:
        D = librosa.stft(audio, n_fft=self.n_fft, hop_length=self.hop_length, win_length=self.win_length)
        mag, phase = librosa.magphase(D)
        
        noise_frames = int(noise_estimation_duration * self.sample_rate / self.hop_length)
        noise_mag = np.mean(mag[:, :noise_frames], axis=1, keepdims=True)
        
        alpha = 2.0
        beta = 0.01
        mag_clean = np.maximum(mag - alpha * noise_mag, beta * mag)
        
        D_clean = mag_clean * phase
        audio_clean = librosa.istft(D_clean, hop_length=self.hop_length, win_length=self.win_length)
        
        return audio_clean

    def _wiener_filter(self, audio: np.ndarray, noise: np.ndarray) -> np.ndarray:
        noise_power = np.mean(noise ** 2)
        signal_power = np.mean(audio ** 2)
        snr = signal_power / (noise_power + 1e-10)
        
        if snr < 1:
            return wiener(audio, mysize=5)
        return audio

    def _butter_bandpass(self, audio: np.ndarray, lowcut: int = 100, highcut: int = 7000, order: int = 4) -> np.ndarray:
        nyq = 0.5 * self.sample_rate
        low = lowcut / nyq
        high = highcut / nyq
        b, a = butter(order, [low, high], btype='band')
        return lfilter(b, a, audio)

    def _cepstral_dereverberation(self, audio: np.ndarray) -> np.ndarray:
        D = librosa.stft(audio, n_fft=self.n_fft, hop_length=self.hop_length)
        mag, phase = librosa.magphase(D)
        
        cepstrum = np.fft.ifft(np.log(mag + 1e-10), axis=0)
        
        lifter = np.ones_like(cepstrum)
        quefrency = np.arange(cepstrum.shape[0])
        lifter[quefrency > 50] = 0.01
        lifter[quefrency < 2] = 0.5
        
        mag_clean = np.exp(np.real(np.fft.fft(cepstrum * lifter, axis=0)))
        
        D_clean = mag_clean * phase
        audio_clean = librosa.istft(D_clean, hop_length=self.hop_length)
        
        return audio_clean

    def process_audio_file(
        self, 
        audio_path: Optional[str] = None,
        audio_data: Optional[bytes] = None,
        output_path: Optional[str] = None
    ) -> Tuple[np.ndarray, int]:
        if audio_data is not None:
            audio, sr = librosa.load(io.BytesIO(audio_data), sr=self.sample_rate, mono=True)
        elif audio_path is not None:
            audio, sr = librosa.load(audio_path, sr=self.sample_rate, mono=True)
        else:
            raise ValueError("Either audio_path or audio_data must be provided")

        if len(audio) == 0:
            raise ValueError("Empty audio file")

        audio = self._preemphasis(audio)
        audio = self._butter_bandpass(audio)
        audio = self._spectral_subtraction(audio)
        audio = self._cepstral_dereverberation(audio)
        
        noise_samples = int(0.2 * self.sample_rate)
        if len(audio) > noise_samples:
            noise = audio[:noise_samples]
            audio = self._wiener_filter(audio, noise)

        audio = librosa.util.normalize(audio)

        if output_path is not None:
            sf.write(output_path, audio, self.sample_rate)

        return audio, self.sample_rate

    def process_audio_array(
        self, 
        audio: np.ndarray, 
        sr: int
    ) -> Tuple[np.ndarray, int]:
        if sr != self.sample_rate:
            audio = librosa.resample(audio, orig_sr=sr, target_sr=self.sample_rate)

        audio = self._preemphasis(audio)
        audio = self._butter_bandpass(audio)
        audio = self._spectral_subtraction(audio)
        audio = self._cepstral_dereverberation(audio)
        audio = librosa.util.normalize(audio)

        return audio, self.sample_rate
