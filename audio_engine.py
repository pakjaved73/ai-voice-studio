Python

import io
import numpy as np
import soundfile as sf

from scipy.signal import butter, sosfiltfilt, sosfilt, stft, istft


def _db_gain(db):
    return 10 ** (db / 20.0)


def _safe_audio(audio):
    audio = np.asarray(audio, dtype=np.float32)

    if audio.ndim not in (1, 2):
        raise ValueError("Only mono and stereo audio are supported.")

    if audio.ndim == 2 and audio.shape[1] > 2:
        raise ValueError("Maximum two audio channels supported.")

    if audio.size == 0:
        raise ValueError("Audio is empty.")

    return np.clip(
        np.nan_to_num(audio, nan=0.0, posinf=0.0, neginf=0.0),
        -1.0, 1.0
    )


def _filter(audio, sr, cutoff, kind):
    cutoff = min(float(cutoff), sr * 0.49)

    if cutoff <= 0 or len(audio) < 16:
        return audio.copy()

    sos = butter(2, cutoff, btype=kind, fs=sr, output="sos")

    try:
        return sosfiltfilt(sos, audio)
    except ValueError:
        return sosfilt(sos, audio)


def _voice_eq(audio, sr, bass_db=0, treble_db=1):
    low = _filter(audio, sr, 180, "lowpass")
    high = audio - _filter(audio, sr, min(3500, sr * 0.4), "lowpass")

    return (
        audio
        + (_db_gain(bass_db) - 1) * low
        + (_db_gain(treble_db) - 1) * high
    )


def _noise_reduction(audio, sr, strength=0.45):
    if strength <= 0 or len(audio) < 256:
        return audio

    nperseg = min(1024, len(audio))
    noverlap = nperseg * 3 // 4

    _, _, spectrum = stft(
        audio,
        fs=sr,
        nperseg=nperseg,
        noverlap=noverlap
    )

    magnitude = np.abs(spectrum)
    noise_floor = np.percentile(
        magnitude, 20, axis=1, keepdims=True
    )

    threshold = noise_floor * (1.4 + strength)
    mask = magnitude / (magnitude + threshold + 1e-8)

    mask = np.clip(
        1 - strength * (1 - mask),
        0.20,
        1.0
    )

    _, output = istft(
        spectrum * mask,
        fs=sr,
        nperseg=nperseg,
        noverlap=noverlap
    )

    result = np.zeros_like(audio)
    count = min(len(audio), len(output))
    result[:count] = output[:count]

    return result


def _compress(audio, sr, amount=35):
    amount = np.clip(amount, 0, 100)

    if amount == 0:
        return audio

    threshold_db = -24 + amount * 0.08
    ratio = 1.5 + amount / 25.0

    envelope = np.abs(audio)

    sos = butter(
        2,
        min(10, sr * 0.1),
        btype="lowpass",
        fs=sr,
        output="sos"
    )

    envelope = np.maximum(sosfilt(sos, envelope), 1e-7)

    level_db = 20 * np.log10(envelope)

    compressed_db = np.where(
        level_db > threshold_db,
        threshold_db + (level_db - threshold_db) / ratio,
        level_db
    )

    gain_db = compressed_db - level_db

    return audio * (10 ** (gain_db / 20))


def _reverb(audio, sr, amount=12):
    amount = np.clip(amount, 0, 50)

    if amount == 0:
        return audio

    # Natural multi-delay room ambience
    result = audio.copy()

    delays = [0.035, 0.055, 0.078, 0.105]
    levels = [0.22, 0.15, 0.10, 0.06]

    wet = amount / 50.0

    for delay, level in zip(delays, levels):
        samples = int(sr * delay)

        if samples < len(audio):
            delayed = np.zeros_like(audio)
            delayed[samples:] = audio[:-samples]
            result += delayed * level * wet

    return audio * (1 - wet * 0.25) + result * (wet * 0.25)


def _process_channel(
    audio,
    sr,
    noise_reduction,
    bass_db,
    treble_db,
    reverb_percent,
    compression_percent
):
    audio = audio - np.mean(audio)

    audio = _filter(audio, sr, 75, "highpass")

    audio = _noise_reduction(
        audio, sr, noise_reduction
    )

    audio = _voice_eq(
        audio, sr, bass_db, treble_db
    )

    audio = _compress(
        audio, sr, compression_percent
    )

    audio = _reverb(
        audio, sr, reverb_percent
    )

    return audio


def enhance_audio(
    audio,
    sr,
    noise_reduction=0.45,
    reverb_percent=12,
    bass_db=0,
    treble_db=1,
    compression_percent=35
):
    if sr < 8000:
        raise ValueError("Sample rate must be at least 8000 Hz.")

    if not 0 <= noise_reduction <= 1:
        raise ValueError("Noise reduction must be between 0 and 1.")

    audio = _safe_audio(audio)

    if audio.ndim == 1:
        enhanced = _process_channel(
            audio, sr, noise_reduction, bass_db,
            treble_db, reverb_percent, compression_percent
        )
    else:
        channels = []

        for i in range(audio.shape[1]):
            channels.append(
                _process_channel(
                    audio[:, i], sr, noise_reduction,
                    bass_db, treble_db,
                    reverb_percent, compression_percent
                )
            )

        enhanced = np.column_stack(channels)

    # Final peak protection
    peak = np.max(np.abs(enhanced))

    if peak > 1e-8:
        enhanced *= min(_db_gain(-1) / peak, 1.0)

    return np.clip(enhanced, -0.99, 0.99).astype(np.float32)


def to_mp3(audio, sr=None, bitrate=192):
    """
    Supports both:
    to_mp3(audio_array, sample_rate)
    to_mp3(wav_bytes)
    """

    import lameenc

    if isinstance(audio, (bytes, bytearray)):
        audio, sr = sf.read(
            io.BytesIO(audio),
            dtype="float32",
            always_2d=True
        )

    if sr is None:
        raise ValueError("Sample rate is required.")

    audio = _safe_audio(audio)

    if audio.ndim == 1:
        audio = audio.reshape(-1, 1)

    pcm = (
        np.clip(audio, -1, 1) * 32767
    ).astype("<i2")

    encoder = lameenc.Encoder()
    encoder.set_bit_rate(int(bitrate))
    encoder.set_in_sample_rate(int(sr))
    encoder.set_channels(audio.shape[1])
    encoder.set_quality(2)

    result = encoder.encode(pcm.tobytes())
    result += encoder.flush()

    return result
