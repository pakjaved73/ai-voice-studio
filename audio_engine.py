import io
import numpy as np
from scipy.signal import butter, sosfilt

def _db_gain(db):
    return 10 ** (db / 20.0)

def _high_low_eq(x, sr, bass_db=0, treble_db=0):
    y = x.copy()
    if abs(bass_db) > 0.01:
        sos = butter(2, 180, btype="lowpass", fs=sr, output="sos")
        low = sosfilt(sos, y, axis=0)
        y = y + low * (_db_gain(bass_db) - 1)
    if abs(treble_db) > 0.01:
        sos = butter(2, 3500, btype="highpass", fs=sr, output="sos")
        high = sosfilt(sos, y, axis=0)
        y = y + high * (_db_gain(treble_db) - 1)
    return y

def _compress(x, amount):
    if amount <= 0:
        return x
    threshold = 0.45
    ratio = 1.0 + amount / 18.0
    a = np.abs(x)
    over = a > threshold
    y = x.copy()
    y[over] = np.sign(x[over]) * (threshold + (a[over] - threshold) / ratio)
    return y

def _reverb(x, sr, percent):
    if percent <= 0:
        return x
    # Short, subtle multi-tap ambience; suitable as a simple starter effect.
    y = x.copy()
    wet = percent / 100.0 * 0.35
    for delay_ms, gain in [(55, 0.45), (95, 0.28), (145, 0.16)]:
        n = int(sr * delay_ms / 1000)
        if n > 0 and n < len(x):
            y[n:] += x[:-n] * wet * gain
    return y

def enhance_audio(audio, sr, noise_reduction=True, reverb_percent=12, bass_db=0, treble_db=1, compression_percent=35):
    x = np.asarray(audio, dtype=np.float32)
    if x.ndim == 1:
        x = x[:, None]
    y = x.copy()

    if noise_reduction:
        try:
            import noisereduce as nr
            channels = []
            for ch in range(y.shape[1]):
                channels.append(nr.reduce_noise(y=y[:, ch], sr=sr, prop_decrease=0.65))
            y = np.stack(channels, axis=1).astype(np.float32)
        except Exception:
            # Continue with the remaining processing if noise reduction is unavailable.
            pass

    y = _high_low_eq(y, sr, bass_db, treble_db)
    y = _compress(y, compression_percent)
    y = _reverb(y, sr, reverb_percent)

    peak = np.max(np.abs(y)) if y.size else 0
    if peak > 0:
        y = y * min(0.95 / peak, 1.0)
    return np.clip(y, -1.0, 1.0)

def to_mp3(wav_bytes):
    from pydub import AudioSegment
    audio = AudioSegment.from_file(io.BytesIO(wav_bytes), format="wav")
    out = io.BytesIO()
    audio.export(out, format="mp3", bitrate="192k")
    return out.getvalue()
