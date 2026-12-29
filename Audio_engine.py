"""
AI Voice Studio PRO - Vocal Processing Engine

Offline vocal processing chain:
1. Optional noise reduction (requires noisereduce)
2. High-pass rumble cleanup
3. Low / presence / high-frequency tone shaping
4. Gentle de-essing
5. Smooth vocal compression
6. Optional stereo widening (subtle)
7. Room / studio reverb
8. Peak-safe output gain

This is a practical DSP vocal chain, not a generative voice-conversion model.
It preserves the performer's original voice.
"""

import io
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt


def _db_gain(db):
    return 10.0 ** (float(db) / 20.0)


def _as_stereo_float(audio):
    x = np.asarray(audio, dtype=np.float32)

    if x.ndim == 1:
        x = x[:, None]

    if x.ndim != 2 or x.shape[0] == 0:
        raise ValueError("Audio data is empty or has an unsupported shape.")

    if x.shape[1] > 2:
        # Downmix multichannel input safely to stereo.
        x = x[:, :2]

    return np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)


def _safe_filter(sos, x):
    """Use zero-phase filtering for offline files, with a short-file fallback."""
    try:
        return sosfiltfilt(sos, x, axis=0).astype(np.float32)
    except ValueError:
        return sosfilt(sos, x, axis=0).astype(np.float32)


def _highpass(x, sr, cutoff=75):
    cutoff = min(float(cutoff), sr * 0.42)
    if cutoff <= 5:
        return x
    sos = butter(2, cutoff, btype="highpass", fs=sr, output="sos")
    return _safe_filter(sos, x)


def _tone_eq(x, sr, bass_db=0, treble_db=0, presence_db=1):
    """
    Smooth broad tone controls:
    bass shelf approximation, presence band, and high shelf approximation.
    """
    y = x.copy()

    # Low shelf approximation below ~180 Hz.
    if abs(bass_db) > 0.01:
        cutoff = min(180.0, sr * 0.35)
        sos = butter(2, cutoff, btype="lowpass", fs=sr, output="sos")
        low = _safe_filter(sos, y)
        y = y + low * (_db_gain(bass_db) - 1.0)

    # Presence band helps speech intelligibility; avoid excessive boost.
    if abs(presence_db) > 0.01:
        low_cut = min(1800.0, sr * 0.25)
        high_cut = min(4800.0, sr * 0.45)
        if high_cut > low_cut + 100:
            sos = butter(
                2, [low_cut, high_cut],
                btype="bandpass", fs=sr, output="sos"
            )
            band = _safe_filter(sos, y)
            y = y + band * (_db_gain(np.clip(presence_db, -4, 4)) - 1.0)

    # High shelf approximation above ~4 kHz.
    if abs(treble_db) > 0.01:
        cutoff = min(4000.0, sr * 0.42)
        if cutoff < sr * 0.48:
            sos = butter(2, cutoff, btype="highpass", fs=sr, output="sos")
            high = _safe_filter(sos, y)
            y = y + high * (_db_gain(treble_db) - 1.0)

    return y.astype(np.float32)


def _deesser(x, sr, amount=35):
    """
    Gentle dynamic reduction in the sibilance band.
    amount is 0..100. This is intentionally conservative.
    """
    if amount <= 0 or sr < 10000:
        return x

    upper = min(9500.0, sr * 0.45)
    lower = min(5200.0, upper - 500)
    if upper <= lower:
        return x

    sos = butter(2, [lower, upper], btype="bandpass", fs=sr, output="sos")
    sib = _safe_filter(sos, x)

    # Smooth amplitude envelope per channel.
    rectified = np.abs(sib)
    env_sos = butter(1, min(18.0, sr * 0.1), btype="lowpass", fs=sr, output="sos")
    env = _safe_filter(env_sos, rectified)

    # Adaptive threshold based on the signal's typical sibilance level.
    threshold = np.maximum(np.percentile(env, 75, axis=0, keepdims=True) * 1.25, 0.012)
    over = np.maximum(env - threshold, 0.0)
    strength = np.clip(amount / 100.0, 0.0, 1.0) * 0.62
    reduction = 1.0 - strength * np.clip(over / (env + 1e-8), 0.0, 1.0)

    return (x - sib + sib * reduction).astype(np.float32)


def _compress(x, amount=35, threshold_db=-18.0, ratio_max=4.0):
    """
    Smooth feed-forward compressor with attack/release envelope.
    amount 0..100 controls ratio and compression strength.
    """
    amount = float(np.clip(amount, 0, 100))
    if amount <= 0:
        return x

    ratio = 1.0 + (ratio_max - 1.0) * (amount / 100.0)
    threshold = _db_gain(threshold_db)
    attack_coeff = 0.012
    release_coeff = 0.0018

    y = np.empty_like(x, dtype=np.float32)
    for ch in range(x.shape[1]):
        signal = x[:, ch]
        envelope = np.zeros(len(signal), dtype=np.float32)
        previous = 0.0

        for i, sample in enumerate(signal):
            level = abs(float(sample))
            coeff = attack_coeff if level > previous else release_coeff
            previous = coeff * previous + (1.0 - coeff) * level
            envelope[i] = previous

        over_db = np.maximum(
            20.0 * np.log10(np.maximum(envelope, 1e-8) / threshold),
            0.0,
        )
        compressed_db = over_db * (1.0 - 1.0 / ratio)
        gain = 10.0 ** (-compressed_db / 20.0)
        y[:, ch] = signal * gain.astype(np.float32)

    # Gentle makeup gain, capped to avoid surprise loudness jumps.
    makeup_db = min(3.0, amount * 0.025)
    y *= _db_gain(makeup_db)
    return y


def _stereo_width(x, width=1.08):
    """Subtle mid-side width control. Mono remains mono."""
    if x.shape[1] < 2:
        return x

    width = float(np.clip(width, 0.8, 1.25))
    left = x[:, 0]
    right = x[:, 1]
    mid = (left + right) * 0.5
    side = (left - right) * 0.5 * width

    out = np.column_stack((mid + side, mid - side))
    return out.astype(np.float32)


def _reverb(x, sr, percent=12):
    """
    Lightweight stereo-friendly early reflections plus feedback ambience.
    Keep the setting modest for clear vocals.
    """
    percent = float(np.clip(percent, 0, 50))
    if percent <= 0:
        return x

    wet = percent / 100.0 * 0.28
    dry = 1.0 - wet * 0.55
    y = x * dry

    # Short early reflections. Delays are kept short to avoid obvious echo.
    taps = [
        (0.031, 0.32),
        (0.047, 0.24),
        (0.071, 0.17),
        (0.093, 0.11),
    ]

    for delay_seconds, tap_gain in taps:
        delay = max(1, int(sr * delay_seconds))
        if delay < len(x):
            y[delay:] += x[:-delay] * (wet * tap_gain)

    # A quiet, decaying tail.
    delay = max(1, int(sr * 0.113))
    if delay < len(x):
        feedback = np.zeros_like(x)
        feedback[delay:] = y[:-delay] * 0.22
        y += feedback * wet * 0.45

    return y.astype(np.float32)


def _soft_limiter(x, ceiling_db=-1.0):
    """Smoothly control peaks and leave headroom for export."""
    ceiling = _db_gain(ceiling_db)
    peak = float(np.max(np.abs(x))) if x.size else 0.0

    if peak <= 1e-9:
        return x

    # Only apply gain reduction when the signal exceeds the ceiling.
    if peak > ceiling:
        x = x * (ceiling / peak)

    # Soft saturation catches occasional inter-sample-like overs.
    x = np.tanh(x / ceiling) * ceiling
    return np.clip(x, -0.999, 0.999).astype(np.float32)


def enhance_audio(
    audio,
    sr,
    noise_reduction=True,
    reverb_percent=12,
    bass_db=0,
    treble_db=1,
    compression_percent=35,
    presence_db=1,
    deesser_percent=35,
    stereo_width=1.08,
    limiter_ceiling_db=-1.0,
):
    """
    Main function used by app.py.

    Existing app.py arguments remain compatible. Additional controls are
    optional, so older calls continue to work.
    """
    if sr is None or sr < 8000:
        raise ValueError("Sample rate must be at least 8000 Hz.")

    x = _as_stereo_float(audio)

    # 1. Remove low-frequency handling/room rumble.
    y = _highpass(x, sr, cutoff=70)

    # 2. Optional AI/statistical noise reduction.
    if noise_reduction:
        try:
            import noisereduce as nr

            cleaned = []
            for ch in range(y.shape[1]):
                channel = nr.reduce_noise(
                    y=y[:, ch],
                    sr=sr,
                    prop_decrease=0.72,
                    stationary=False,
                )
                cleaned.append(channel)
            y = np.stack(cleaned, axis=1).astype(np.float32)
        except ImportError:
            # App remains usable without the optional package.
            pass
        except Exception:
            # Avoid stopping the whole audio chain if noise reduction fails.
            pass

    # 3. Broad tonal shaping.
    y = _tone_eq(
        y,
        sr,
        bass_db=bass_db,
        treble_db=treble_db,
        presence_db=presence_db,
    )

    # 4. Control sharp sibilance.
    y = _deesser(y, sr, amount=deesser_percent)

    # 5. Smooth vocal dynamics.
    y = _compress(y, amount=compression_percent)

    # 6. Subtle stereo image enhancement.
    y = _stereo_width(y, width=stereo_width)

    # 7. Add room ambience after compression.
    y = _reverb(y, sr, percent=reverb_percent)

    # 8. Final peak control.
    y = _soft_limiter(y, ceiling_db=limiter_ceiling_db)

    return np.nan_to_num(
        y.astype(np.float32),
        nan=0.0,
        posinf=0.0,
        neginf=0.0,
    )


def to_mp3(wav_bytes):
    """Convert WAV bytes to 192 kbps MP3 using pydub + FFmpeg."""
    from pydub import AudioSegment

    audio = AudioSegment.from_file(io.BytesIO(wav_bytes), format="wav")
    output = io.BytesIO()
    audio.export(output, format="mp3", bitrate="192k")
    return output.getvalue()
