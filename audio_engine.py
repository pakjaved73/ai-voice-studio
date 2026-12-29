
import io
import numpy as np
import soundfile as sf

from scipy.signal import (
    butter,
    sosfiltfilt,
    sosfilt,
    stft,
    istft
)


def _safe_audio(audio):
    """Convert audio into clean floating-point samples."""
    audio = np.asarray(audio, dtype=np.float32)

    if audio.ndim not in (1, 2):
        raise ValueError("Audio must be mono or stereo.")

    if audio.ndim == 2 and audio.shape[1] > 2:
        raise ValueError("Only mono and stereo audio are supported.")

    audio = np.nan_to_num(
        audio,
        nan=0.0,
        posinf=0.0,
        neginf=0.0
    )

    if audio.size == 0:
        raise ValueError("Audio file is empty.")

    return np.clip(audio, -1.0, 1.0)


def _db_gain(db):
    return 10 ** (db / 20.0)


def _filter(audio, sr, cutoff, kind):
    nyquist = sr / 2

    if cutoff >= nyquist:
        return audio

    sos = butter(
        2,
        cutoff,
        btype=kind,
        fs=sr,
        output="sos"
    )

    return sosfiltfilt(sos, audio)


def _voice_eq(audio, sr, bass_db=2.0, treble_db=2.5):
    """Gentle bass and treble enhancement."""

    low = _filter(audio, sr, 180, "lowpass")
    high = audio - _filter(audio, sr, 3500, "lowpass")

    result = (
        audio
        + (_db_gain(bass_db) - 1) * low
        + (_db_gain(treble_db) - 1) * high
    )

    return result


def _noise_reduction(audio, sr, strength=0.45):
    """Soft spectral noise reduction."""

    if strength <= 0:
        return audio

    nperseg = min(1024, len(audio))

    if nperseg < 128:
        return audio

    noverlap = nperseg * 3 // 4

    frequencies, times, spectrum = stft(
        audio,
        fs=sr,
        nperseg=nperseg,
        noverlap=noverlap
    )

    magnitude = np.abs(spectrum)

    noise_floor = np.percentile(
        magnitude,
        20,
        axis=1,
        keepdims=True
    )

    threshold = noise_floor * (1.4 + strength)

    mask = magnitude / (magnitude + threshold + 1e-8)

    mask = np.clip(
        1.0 - strength * (1.0 - mask),
        0.25,
        1.0
    )

    cleaned = spectrum * mask

    _, output = istft(
        cleaned,
        fs=sr,
        nperseg=nperseg,
        noverlap=noverlap
    )

    return output[:len(audio)]


def _compress(audio, sr, threshold_db=-18, ratio=2.5):
    """Smooth voice compression."""

    threshold = _db_gain(threshold_db)

    envelope_sos = butter(
        2,
        min(10, sr * 0.1),
        btype="lowpass",
        fs=sr,
        output="sos"
    )

    envelope = sosfilt(
        envelope_sos,
        np.abs(audio)
    )

    envelope = np.maximum(envelope, 1e-7)

    level_db = 20 * np.log10(envelope)

    compressed_db = np.where(
        level_db > threshold_db,
        threshold_db + (
            level_db - threshold_db
        ) / ratio,
        level_db
    )

    gain_db = compressed_db - level_db

    return audio * _db_gain(0) * (
        10 ** (gain_db / 20)
    ) * _db_gain(2.0)


def _process_channel(
    audio,
    sr,
    noise_reduction=0.45,
    bass_db=2.0,
    treble_db=2.5
):
    # Remove DC offset
    audio = audio - np.mean(audio)

    # Remove low-frequency rumble
    audio = _filter(audio, sr, 75, "highpass")

    # Remove unwanted high-frequency noise
    audio = _filter(
        audio,
        sr,
        min(16000, sr * 0.45),
        "lowpass"
    )

    # Reduce background noise
    audio = _noise_reduction(
        audio,
        sr,
        noise_reduction
    )

    # Improve voice tone
    audio = _voice_eq(
        audio,
        sr,
        bass_db,
        treble_db
    )

    # Balance loud and soft parts
    audio = _compress(audio, sr)

    return audio


def enhance_audio(
    audio,
    sr,
    noise_reduction=0.45,
    bass_db=2.0,
    treble_db=2.5
):
    """
    Professional-style voice enhancement.

    Input:
        audio: NumPy audio samples
        sr: Sample rate

    Output:
        Enhanced NumPy audio samples
    """

    if sr < 8000:
        raise ValueError("Sample rate must be at least 8000 Hz.")

    if not 0 <= noise_reduction <= 1:
        raise ValueError("Noise reduction must be between 0 and 1.")

    audio = _safe_audio(audio)

    if audio.ndim == 1:
        enhanced = _process_channel(
            audio,
            sr,
            noise_reduction,
            bass_db,
            treble_db
        )
    else:
        channels = []

        for channel in range(audio.shape[1]):
            result = _process_channel(
                audio[:, channel],
                sr,
                noise_reduction,
                bass_db,
                treble_db
            )
            channels.append(result)

        enhanced = np.column_stack(channels)

    # Peak protection and final normalization
    peak = np.max(np.abs(enhanced))

    if peak > 1e-8:
        target_peak = _db_gain(-1.0)
        enhanced = enhanced * min(
            target_peak / peak,
            1.0
        )

    return np.clip(
        enhanced,
        -0.99,
        0.99
    ).astype(np.float32)


def to_mp3(audio, sr, bitrate=192):
    """
    Export enhanced audio as MP3.

    Requires lameenc package.
    Returns MP3 bytes.
    """

    import lameenc

    audio = _safe_audio(audio)

    if audio.ndim == 1:
        channels = 1
    else:
        channels = audio.shape[1]

    pcm = (
        np.clip(audio, -1, 1) * 32767
    ).astype("<i2")

    encoder = lameenc.Encoder()

    encoder.set_bit_rate(int(bitrate))
    encoder.set_in_sample_rate(int(sr))
    encoder.set_channels(channels)
    encoder.set_quality(2)

    mp3_data = encoder.encode(
        pcm.tobytes()
    )

    mp3_data += encoder.flush()

    return mp3_data
