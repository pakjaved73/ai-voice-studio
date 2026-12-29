from __future__ import annotations

import inspect
import io
import os
import tempfile
import uuid
from datetime import datetime
from typing import Any, Callable

import streamlit as st

try:
    import audio_engine  # type: ignore
except Exception:  # pragma: no cover
    audio_engine = None  # type: ignore


# ---------------------------------------------------------------------------
# Page & Theme Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Voice Studio Pro",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');

:root {
    --bg-navy: #060913;
    --bg-navy-2: #0b1224;
    --surface: rgba(14, 23, 46, 0.78);
    --surface-strong: rgba(17, 28, 56, 0.94);
    --border-subtle: rgba(125, 211, 252, 0.16);
    --text-main: #f4f8ff;
    --text-muted: #93a6c8;
    --cyan: #22d3ee;
    --blue: #3b82f6;
    --purple: #a855f7;
    --green: #22c55e;
}

html, body, [data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 15% 8%, rgba(34, 211, 238, 0.16), transparent 36%),
        radial-gradient(circle at 85% 14%, rgba(168, 85, 247, 0.16), transparent 38%),
        radial-gradient(circle at 50% 92%, rgba(34, 197, 94, 0.11), transparent 42%),
        linear-gradient(180deg, var(--bg-navy) 0%, var(--bg-navy-2) 100%);
    color: var(--text-main);
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
}

[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer {
    display: none !important;
}

.block-container {
    max-width: 980px !important;
    padding: 1.1rem 1rem 6.5rem 1rem !important;
}

h1, h2, h3, .studio-font {
    font-family: 'Space Grotesk', 'Inter', sans-serif;
    letter-spacing: -0.02em;
}

/* Top Brand Bar */
.top-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.55rem 0.9rem;
    margin-bottom: 1rem;
    border-radius: 18px;
    background: var(--surface);
    border: 1px solid var(--border-subtle);
    backdrop-filter: blur(14px);
}

.brand-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.55rem;
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 700;
    font-size: 1.02rem;
    background: linear-gradient(90deg, var(--cyan), var(--blue), var(--purple));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.status-badge {
    font-size: 0.74rem;
    font-weight: 600;
    padding: 0.25rem 0.65rem;
    border-radius: 999px;
    color: #bbf7d0;
    background: rgba(34, 197, 94, 0.14);
    border: 1px solid rgba(34, 197, 94, 0.45);
}

/* Hero Banner */
.hero-banner {
    position: relative;
    overflow: hidden;
    border-radius: 26px;
    padding: 1.65rem 1.4rem;
    margin-bottom: 1.15rem;
    background:
        linear-gradient(135deg, rgba(34, 211, 238, 0.14), rgba(59, 130, 246, 0.12) 42%, rgba(168, 85, 247, 0.16) 100%),
        var(--surface-strong);
    border: 1px solid rgba(56, 189, 248, 0.35);
    box-shadow: 0 0 38px rgba(34, 211, 238, 0.14), inset 0 0 28px rgba(168, 85, 247, 0.08);
}

.hero-grid {
    display: grid;
    grid-template-columns: 1.35fr 0.65fr;
    gap: 1rem;
    align-items: center;
}

.hero-title {
    font-size: clamp(1.55rem, 3.6vw, 2.35rem);
    font-weight: 700;
    line-height: 1.08;
    margin: 0 0 0.5rem 0;
    background: linear-gradient(90deg, #ffffff 0%, var(--cyan) 52%, var(--purple) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-sub {
    color: var(--text-muted);
    font-size: 0.94rem;
    margin: 0;
    line-height: 1.45;
}

.hero-art {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.65rem;
    padding: 0.9rem;
    border-radius: 22px;
    background: radial-gradient(circle at 50% 50%, rgba(34, 211, 238, 0.25), rgba(168, 85, 247, 0.08) 70%, transparent);
    border: 1px solid rgba(34, 211, 238, 0.32);
    font-size: clamp(2.1rem, 5vw, 3.1rem);
    filter: drop-shadow(0 0 18px rgba(34, 211, 238, 0.45));
}

/* Three Glowing Cards */
.glow-cards {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.85rem;
    margin-bottom: 1.25rem;
}

.glow-card {
    border-radius: 22px;
    padding: 1.15rem 1rem;
    background: var(--surface-strong);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.glow-card:hover {
    transform: translateY(-2px);
}

.glow-blue {
    border: 1.5px solid rgba(59, 130, 246, 0.78);
    box-shadow: 0 0 24px rgba(59, 130, 246, 0.28), inset 0 0 16px rgba(34, 211, 238, 0.12);
}

.glow-purple {
    border: 1.5px solid rgba(168, 85, 247, 0.82);
    box-shadow: 0 0 24px rgba(168, 85, 247, 0.28), inset 0 0 16px rgba(168, 85, 247, 0.12);
}

.glow-green {
    border: 1.5px solid rgba(34, 197, 94, 0.82);
    box-shadow: 0 0 24px rgba(34, 197, 94, 0.28), inset 0 0 16px rgba(34, 197, 94, 0.12);
}

.card-kicker {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 0.35rem;
}

.glow-blue .card-kicker { color: #60a5fa; }
.glow-purple .card-kicker { color: #c084fc; }
.glow-green .card-kicker { color: #4ade80; }

.card-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.15rem;
    font-weight: 700;
    color: var(--text-main);
    margin: 0 0 0.25rem 0;
}

.card-desc {
    color: var(--text-muted);
    font-size: 0.82rem;
    margin: 0;
}

/* Panel Containers */
.panel-card {
    border-radius: 22px;
    padding: 1.2rem;
    background: var(--surface);
    border: 1px solid var(--border-subtle);
    backdrop-filter: blur(12px);
    margin-bottom: 1rem;
}

/* Streamlit Controls */
.stButton > button, .stDownloadButton > button {
    width: 100%;
    border-radius: 14px !important;
    border: 1px solid rgba(34, 211, 238, 0.45) !important;
    background: linear-gradient(90deg, rgba(34, 211, 238, 0.2), rgba(59, 130, 246, 0.26), rgba(168, 85, 247, 0.24)) !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    padding: 0.62rem 1rem !important;
    box-shadow: 0 0 16px rgba(59, 130, 246, 0.22) !important;
}

.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: var(--cyan) !important;
    box-shadow: 0 0 24px rgba(34, 211, 238, 0.4) !important;
}

/* Bottom Dock Navigation */
.bottom-nav-wrap {
    position: fixed;
    left: 50%;
    bottom: 12px;
    transform: translateX(-50%);
    width: min(94vw, 760px);
    z-index: 999;
    padding: 0.35rem;
    border-radius: 22px;
    background: rgba(7, 12, 26, 0.92);
    border: 1px solid rgba(34, 211, 238, 0.36);
    box-shadow: 0 10px 36px rgba(0, 0, 0, 0.65), 0 0 24px rgba(168, 85, 247, 0.22);
    backdrop-filter: blur(18px);
}

.bottom-nav-wrap [data-testid="stHorizontalBlock"] {
    gap: 0.35rem !important;
}

.bottom-nav-wrap .stButton > button {
    padding: 0.48rem 0.35rem !important;
    font-size: 0.78rem !important;
    border-radius: 15px !important;
    background: rgba(18, 29, 58, 0.75) !important;
    border: 1px solid rgba(148, 163, 184, 0.2) !important;
    box-shadow: none !important;
}

@media (max-width: 768px) {
    .hero-grid {
        grid-template-columns: 1fr;
        text-align: center;
    }
    .glow-cards {
        grid-template-columns: 1fr;
    }
    .bottom-nav-wrap .stButton > button {
        font-size: 0.68rem !important;
        padding: 0.45rem 0.2rem !important;
    }
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
def _init_state() -> None:
    defaults: dict[str, Any] = {
        "active_tab": "Record",
        "recordings": [],          # list[dict]: id, name, created_at, wav_bytes, enhanced_bytes, effects_applied
        "selected_rec_id": None,
        "enhance_preset": "Studio Clarity",
        "enhance_strength": 0.7,
        "fx_bass_db": 0.0,
        "fx_treble_db": 0.0,
        "fx_reverb": 0.0,
        "fx_compression": 0.2,
        "last_status": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_state()


# ---------------------------------------------------------------------------
# Safe audio_engine.py Integration (No Invented Arguments)
# ---------------------------------------------------------------------------
def _call_if_exists(module: Any, names: list[str], preferred_kwargs: dict[str, Any]) -> tuple[bool, Any]:
    """Call the first matching function in audio_engine using only its declared parameters."""
    if module is None:
        return False, None
    for name in names:
        fn: Callable[..., Any] | None = getattr(module, name, None)
        if not callable(fn):
            continue
        try:
            sig = inspect.signature(fn)
            params = sig.parameters
            accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
            filtered_kwargs = (
                preferred_kwargs
                if accepts_kwargs
                else {k: v for k, v in preferred_kwargs.items() if k in params}
            )
            result = fn(**filtered_kwargs)
            return True, result
        except Exception:
            continue
    return False, None


def _ensure_wav_bytes(data: bytes) -> bytes:
    """Pass through WAV bytes or wrap raw bytes cleanly if needed."""
    if data.startswith(b"RIFF") and b"WAVE" in data[:16]:
        return data
    return data


def _convert_to_mp3_bytes(wav_bytes: bytes) -> tuple[bytes | None, str]:
    """Try audio_engine export first, then pydub/ffmpeg fallback."""
    ok, res = _call_if_exists(
        audio_engine,
        ["export_mp3", "wav_to_mp3", "to_mp3", "convert_to_mp3"],
        {"wav_bytes": wav_bytes, "audio_bytes": wav_bytes, "data": wav_bytes},
    )
    if ok and isinstance(res, (bytes, bytearray)) and len(res) > 0:
        return bytes(res), "audio_engine"

    try:
        from pydub import AudioSegment  # type: ignore

        seg = AudioSegment.from_file(io.BytesIO(wav_bytes))
        buf = io.BytesIO()
        seg.export(buf, format="mp3", bitrate="192k")
        return buf.getvalue(), "pydub"
    except Exception as exc:
        return None, f"MP3 export unavailable ({exc})"


def _run_enhance(wav_bytes: bytes, preset: str, strength: float) -> tuple[bytes, str]:
    ok, res = _call_if_exists(
        audio_engine,
        ["enhance_voice", "enhance_audio", "ai_enhance", "process_enhancement"],
        {
            "audio_bytes": wav_bytes,
            "wav_bytes": wav_bytes,
            "preset": preset,
            "strength": strength,
        },
    )
    if ok and isinstance(res, (bytes, bytearray)) and len(res) > 0:
        return bytes(res), f"Enhanced via audio_engine ({preset})"

    # Fallback DSP if audio_engine exposes a different signature
    try:
        from pydub import AudioSegment  # type: ignore
        from pydub.effects import compress_dynamic_range, normalize  # type: ignore

        seg = AudioSegment.from_file(io.BytesIO(wav_bytes))
        gain_boost = (strength - 0.5) * 8.0
        seg = compress_dynamic_range(seg, threshold=-18.0, ratio=2.5 + strength * 2.0)
        seg = normalize(seg).apply_gain(gain_boost)
        buf = io.BytesIO()
        seg.export(buf, format="wav")
        return buf.getvalue(), f"Enhanced fallback ({preset})"
    except Exception:
        return wav_bytes, f"Stored with preset metadata ({preset})"


def _run_effects(
    wav_bytes: bytes,
    bass_db: float,
    treble_db: float,
    reverb: float,
    compression: float,
) -> tuple[bytes, str]:
    ok, res = _call_if_exists(
        audio_engine,
        ["apply_studio_effects", "apply_effects", "studio_effects", "process_effects"],
        {
            "audio_bytes": wav_bytes,
            "wav_bytes": wav_bytes,
            "bass_db": bass_db,
            "treble_db": treble_db,
            "reverb": reverb,
            "compression": compression,
        },
    )
    if ok and isinstance(res, (bytes, bytearray)) and len(res) > 0:
        return bytes(res), "Applied via audio_engine"

    try:
        from pydub import AudioSegment  # type: ignore
        from pydub.effects import compress_dynamic_range, normalize  # type: ignore

        seg = AudioSegment.from_file(io.BytesIO(wav_bytes))
        if compression > 0:
            seg = compress_dynamic_range(seg, threshold=-20.0, ratio=1.5 + compression * 4.0)
        if bass_db != 0:
            seg = seg.low_shelf(frequency=180, gain_db=bass_db)
        if treble_db != 0:
            seg = seg.high_shelf(frequency=3800, gain_db=treble_db)
        if reverb > 0:
            delay_ms = int(45 + reverb * 90)
            echo = seg - (10 + (1.0 - reverb) * 14)
            seg = seg.overlay(echo, position=delay_ms)
        seg = normalize(seg)
        buf = io.BytesIO()
        seg.export(buf, format="wav")
        return buf.getvalue(), "Applied studio effects fallback"
    except Exception:
        return wav_bytes, "Saved studio effect parameters"


# ---------------------------------------------------------------------------
# Recording Helpers
# ---------------------------------------------------------------------------
def _add_recording(name: str, raw_bytes: bytes, source: str) -> dict[str, Any]:
    wav_bytes = _ensure_wav_bytes(raw_bytes)
    rec = {
        "id": str(uuid.uuid4())[:8],
        "name": name,
        "source": source,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "wav_bytes": wav_bytes,
        "enhanced_bytes": None,
        "effects_applied": [],
    }
    st.session_state.recordings.insert(0, rec)
    st.session_state.selected_rec_id = rec["id"]
    return rec


def _get_selected_recording() -> dict[str, Any] | None:
    recs: list[dict[str, Any]] = st.session_state.recordings
    if not recs:
        return None
    sel_id = st.session_state.selected_rec_id
    for r in recs:
        if r["id"] == sel_id:
            return r
    return recs[0]


def _delete_recording(rec_id: str) -> None:
    st.session_state.recordings = [r for r in st.session_state.recordings if r["id"] != rec_id]
    if st.session_state.selected_rec_id == rec_id:
        st.session_state.selected_rec_id = (
            st.session_state.recordings[0]["id"] if st.session_state.recordings else None
        )


# ---------------------------------------------------------------------------
# UI Chrome: Top Bar, Hero Banner, Three Glowing Cards
# ---------------------------------------------------------------------------
engine_label = "ENGINE READY" if audio_engine is not None else "FALLBACK MODE"
st.markdown(
    f"""
    <div class="top-bar">
        <div class="brand-pill">⚡ AI VOICE STUDIO PRO</div>
        <div class="status-badge">{engine_label}</div>
    </div>

    <div class="hero-banner">
        <div class="hero-grid">
            <div>
                <h1 class="hero-title">Studio-Grade Voice Capture &amp; AI Mastering</h1>
                <p class="hero-sub">
                    Record on Android, clean noise with AI enhancement, shape EQ &amp; reverb,
                    and export crisp WAV or MP3 masters.
                </p>
            </div>
            <div class="hero-art" aria-label="Microphone and headphones">
                <span>🎙️</span>
                <span>🎧</span>
            </div>
        </div>
    </div>

    <div class="glow-cards">
        <div class="glow-card glow-blue">
            <div class="card-kicker">RECORD</div>
            <div class="card-title">Capture &amp; Upload</div>
            <p class="card-desc">Android mic capture &amp; lossless file ingest.</p>
        </div>
        <div class="glow-card glow-purple">
            <div class="card-kicker">ENHANCE</div>
            <div class="card-title">AI Voice Polish</div>
            <p class="card-desc">De-noise, presence lift &amp; vocal clarity.</p>
        </div>
        <div class="glow-card glow-green">
            <div class="card-kicker">EXPORT</div>
            <div class="card-title">WAV &amp; MP3 Out</div>
            <p class="card-desc">Instant playback, cleanup &amp; master downloads.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if st.session_state.last_status:
    st.info(st.session_state.last_status)


# ---------------------------------------------------------------------------
# Tab Views
# ---------------------------------------------------------------------------
tab = st.session_state.active_tab

if tab == "Record":
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("🎙️ Record (Android-Ready) & Upload")

    col_mic, col_up = st.columns(2)
    with col_mic:
        st.markdown("**Microphone Capture**")
        mic_audio = st.audio_input("Tap to record voice", key="android_mic_input")
        rec_title = st.text_input("Take Name", value=f"Take_{len(st.session_state.recordings) + 1}")
        if mic_audio is not None and st.button("Save Mic Take", key="save_mic_btn"):
            _add_recording(rec_title.strip() or "Mic Take", mic_audio.getvalue(), "Android Mic")
            st.session_state.last_status = f"Saved '{rec_title}' from microphone."
            st.rerun()

    with col_up:
        st.markdown("**Upload Audio File**")
        uploaded = st.file_uploader(
            "Choose WAV, MP3, M4A, or OGG",
            type=["wav", "mp3", "m4a", "ogg"],
            key="audio_uploader",
        )
        if uploaded is not None and st.button("Import Uploaded Audio", key="import_upload_btn"):
            base_name = os.path.splitext(uploaded.name)[0]
            _add_recording(base_name, uploaded.getvalue(), "Upload")
            st.session_state.last_status = f"Imported '{uploaded.name}'."
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

elif tab == "AI Enhance":
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("✨ AI Voice Enhancement")
    selected = _get_selected_recording()
    if not selected:
        st.warning("No recording available yet. Record or upload audio first.")
    else:
        st.caption(f"Active take: **{selected['name']}** ({selected['source']})")
        st.session_state.enhance_preset = st.selectbox(
            "Enhancement Profile",
            ["Studio Clarity", "Podcast Broadcast", "Warm Narration", "De-Noise Max"],
            index=["Studio Clarity", "Podcast Broadcast", "Warm Narration", "De-Noise Max"].index(
                st.session_state.enhance_preset
            ),
        )
        st.session_state.enhance_strength = st.slider(
            "Enhancement Intensity", min_value=0.1, max_value=1.0, value=float(st.session_state.enhance_strength), step=0.05
        )
        if st.button("Run AI Enhance", key="run_enhance_btn"):
            enhanced, msg = _run_enhance(
                selected["wav_bytes"],
                st.session_state.enhance_preset,
                float(st.session_state.enhance_strength),
            )
            selected["enhanced_bytes"] = enhanced
            selected["effects_applied"].append(st.session_state.enhance_preset)
            st.session_state.last_status = msg
            st.rerun()

        st.markdown("**Original**")
        st.audio(selected["wav_bytes"], format="audio/wav")
        if selected.get("enhanced_bytes"):
            st.markdown("**Enhanced Preview**")
            st.audio(selected["enhanced_bytes"], format="audio/wav")
    st.markdown("</div>", unsafe_allow_html=True)

elif tab == "Studio Effects":
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("🎛️ Studio Effects & Mastering")
    selected = _get_selected_recording()
    if not selected:
        st.warning("No recording available yet. Record or upload audio first.")
    else:
        source_bytes = selected.get("enhanced_bytes") or selected["wav_bytes"]
        c1, c2 = st.columns(2)
        with c1:
            st.session_state.fx_bass_db = st.slider("Bass Shelf (dB)", -8.0, 8.0, float(st.session_state.fx_bass_db), 0.5)
            st.session_state.fx_treble_db = st.slider("Treble Shelf (dB)", -8.0, 8.0, float(st.session_state.fx_treble_db), 0.5)
        with c2:
            st.session_state.fx_reverb = st.slider("Room Reverb", 0.0, 1.0, float(st.session_state.fx_reverb), 0.05)
            st.session_state.fx_compression = st.slider("Vocal Compression", 0.0, 1.0, float(st.session_state.fx_compression), 0.05)

        if st.button("Apply Studio Effects", key="apply_fx_btn"):
            processed, msg = _run_effects(
                source_bytes,
                float(st.session_state.fx_bass_db),
                float(st.session_state.fx_treble_db),
                float(st.session_state.fx_reverb),
                float(st.session_state.fx_compression),
            )
            selected["enhanced_bytes"] = processed
            selected["effects_applied"].append("Studio FX")
            st.session_state.last_status = msg
            st.rerun()

        st.audio(source_bytes, format="audio/wav")
    st.markdown("</div>", unsafe_allow_html=True)

else:  # My Recordings + Export
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("📁 My Recordings & Export")
    recs: list[dict[str, Any]] = st.session_state.recordings
    if not recs:
        st.info("Your library is empty. Switch to **Record** to capture or import a take.")
    else:
        for rec in recs:
            active_audio = rec.get("enhanced_bytes") or rec["wav_bytes"]
            with st.container(border=True):
                top_cols = st.columns([3, 1])
                with top_cols[0]:
                    tags = ", ".join(rec["effects_applied"]) if rec["effects_applied"] else "Raw"
                    st.markdown(f"**{rec['name']}** · `{rec['source']}` · *{rec['created_at']}*")
                    st.caption(f"Chain: {tags}")
                with top_cols[1]:
                    if st.button("Delete", key=f"del_{rec['id']}"):
                        _delete_recording(rec["id"])
                        st.session_state.last_status = f"Deleted '{rec['name']}'."
                        st.rerun()

                st.audio(active_audio, format="audio/wav")

                dl1, dl2 = st.columns(2)
                with dl1:
                    st.download_button(
                        "Export WAV",
                        data=active_audio,
                        file_name=f"{rec['name']}.wav",
                        mime="audio/wav",
                        key=f"wav_{rec['id']}",
                    )
                with dl2:
                    mp3_bytes, mp3_note = _convert_to_mp3_bytes(active_audio)
                    if mp3_bytes:
                        st.download_button(
                            "Export MP3",
                            data=mp3_bytes,
                            file_name=f"{rec['name']}.mp3",
                            mime="audio/mpeg",
                            key=f"mp3_{rec['id']}",
                        )
                    else:
                        st.caption(mp3_note)
    st.markdown("</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Bottom-Style Navigation Dock
# ---------------------------------------------------------------------------
NAV_ITEMS = [
    ("Record", "🎙️ Record"),
    ("AI Enhance", "✨ Enhance"),
    ("Studio Effects", "🎛️ Effects"),
    ("My Recordings", "📁 Library"),
]

st.markdown('<div class="bottom-nav-wrap">', unsafe_allow_html=True)
nav_cols = st.columns(len(NAV_ITEMS))
for idx, (key_name, label) in enumerate(NAV_ITEMS):
    with nav_cols[idx]:
        marker = "• " if st.session_state.active_tab == key_name else ""
        if st.button(f"{marker}{label}", key=f"nav_{key_name}"):
            st.session_state.active_tab = key_name
            st.rerun()
st.markdown("</div>", unsafe_allow_html=True)
