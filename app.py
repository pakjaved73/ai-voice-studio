import io
from datetime import datetime

import numpy as np
import soundfile as sf
import streamlit as st

from audio_engine import enhance_audio, to_mp3


# ------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------
st.set_page_config(
    page_title="AI Voice Studio Pro",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ------------------------------------------------------------
# PREMIUM NEON UI
# ------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

    :root {
        --cyan: #20e7ff;
        --blue: #1677ff;
        --purple: #a020f0;
        --pink: #ed35ff;
        --green: #00e6a8;
        --ink: #05091c;
    }

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        color: #f5f8ff;
        background:
          radial-gradient(ellipse at 8% 4%, rgba(0, 119, 255, .20), transparent 30%),
          radial-gradient(ellipse at 95% 12%, rgba(145, 0, 255, .20), transparent 32%),
          radial-gradient(ellipse at 50% 100%, rgba(0, 224, 190, .08), transparent 35%),
          #05091c;
    }

    [data-testid="stHeader"] { background: rgba(4, 8, 25, .75); }
    [data-testid="stSidebar"] { background: #080e29; }
    .block-container { max-width: 1100px; padding-top: 1.2rem; padding-bottom: 3rem; }

    .topline {
        display:flex; justify-content:space-between; align-items:center;
        color:#b8c8f4; font-size:13px; letter-spacing:2px;
        margin: 0 0 14px 0;
    }
    .brand {
        position:relative; overflow:hidden; text-align:center;
        border:1px solid rgba(43,221,255,.75);
        border-radius:25px; padding:30px 18px 27px;
        margin: 8px 0 22px;
        background:linear-gradient(115deg,rgba(0,93,190,.30),rgba(83,0,150,.35));
        box-shadow:0 0 24px rgba(0,183,255,.20), inset 0 0 30px rgba(128,0,255,.12);
    }
    .brand:before {
        content:''; position:absolute; inset:0; pointer-events:none;
        background:linear-gradient(110deg,transparent 20%,rgba(255,255,255,.045),transparent 75%);
    }
    .brand h1 {
        margin:0; font-size:clamp(25px,4vw,42px); line-height:1.2;
        font-weight:900; letter-spacing:1.5px;
        background:linear-gradient(90deg,#fff,#20e7ff 38%,#bd62ff 72%,#ff4bd8);
        -webkit-background-clip:text; background-clip:text; color:transparent;
    }
    .brand p {
        margin:12px 0 0; color:#d8e5ff; letter-spacing:2px;
        font-size:clamp(11px,2vw,15px); font-weight:600;
    }
    .brand .mic { font-size:35px; margin-bottom:5px; }

    .section-title {
        color:#f4f7ff; font-size:25px; font-weight:800;
        margin: 24px 0 5px;
    }
    .subtle { color:#aab9db; font-size:14px; }

    div[data-testid="stTabs"] [data-baseweb="tab-list"] {
        gap:5px; background:rgba(8,16,45,.92);
        border:1px solid rgba(83,116,255,.55);
        border-radius:17px; padding:6px;
        overflow-x:auto;
    }
    div[data-testid="stTabs"] button[role="tab"] {
        color:#dce7ff; border-radius:12px; padding:10px 13px;
        font-weight:650; white-space:nowrap;
    }
    div[data-testid="stTabs"] button[aria-selected="true"] {
        color:#fff; background:linear-gradient(100deg,#075fd9,#7622d5);
        box-shadow:0 0 16px rgba(0,169,255,.25);
    }
    div[data-testid="stTabs"] button[aria-selected="true"] p { color:white; }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border:1px solid rgba(73,139,255,.45) !important;
        border-radius:20px !important;
        background:linear-gradient(135deg,rgba(10,39,91,.76),rgba(24,13,69,.76)) !important;
        box-shadow:0 8px 24px rgba(0,0,0,.18);
    }

    .feature-card {
        border-radius:20px; padding:20px 19px; margin:8px 0;
        background:linear-gradient(110deg,rgba(0,102,220,.32),rgba(13,31,78,.85));
        border:1px solid rgba(24,220,255,.75);
        box-shadow:0 0 17px rgba(0,184,255,.12);
    }
    .feature-card.purple {
        background:linear-gradient(110deg,rgba(130,0,230,.40),rgba(31,13,77,.88));
        border-color:rgba(213,73,255,.8);
        box-shadow:0 0 17px rgba(185,0,255,.12);
    }
    .feature-card.green {
        background:linear-gradient(110deg,rgba(0,170,137,.34),rgba(5,57,70,.88));
        border-color:rgba(0,235,183,.75);
    }
    .feature-card h3 { margin:0 0 5px; font-size:23px; color:#fff; }
    .feature-card p { margin:0; color:#d2e1ff; font-size:14px; }

    .stButton > button, .stDownloadButton > button {
        width:100%; border:1px solid rgba(43,220,255,.75);
        color:white; font-weight:750; border-radius:13px;
        min-height:45px;
        background:linear-gradient(100deg,#075fd9,#6720c9);
        box-shadow:0 0 13px rgba(0,160,255,.16);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color:#fff; color:white;
        background:linear-gradient(100deg,#087de8,#8d22df);
    }
    .stSlider [data-baseweb="slider"] { padding-top:8px; }
    div[data-testid="stAudio"] { border:1px solid rgba(42,200,255,.35); border-radius:14px; }
    .small-note { color:#8fa6d4; font-size:12px; text-align:center; margin-top:22px; }
    .status-pill {
        display:inline-block; padding:5px 11px; border-radius:30px;
        color:#9fffe7; border:1px solid rgba(0,230,168,.5);
        background:rgba(0,230,168,.08); font-size:12px; font-weight:700;
    }
    @media(max-width:600px) {
        .block-container { padding-left: .8rem; padding-right: .8rem; }
        .brand { padding:24px 12px; }
        .section-title { font-size:22px; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------
# SESSION STATE
# ------------------------------------------------------------
defaults = {
    "source_audio": None,
    "source_sr": None,
    "enhanced_audio": None,
    "enhanced_sr": None,
    "recordings": [],
    "active_name": "My Voice Recording",
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def read_audio(uploaded_file):
    """Read uploaded audio into a float32 NumPy array."""
    raw = uploaded_file.getvalue()
    audio, sample_rate = sf.read(io.BytesIO(raw), dtype="float32", always_2d=False)
    if audio.ndim == 2 and audio.shape[1] > 2:
        audio = audio[:, :2]
    return np.asarray(audio, dtype=np.float32), int(sample_rate)


def set_source(uploaded_file):
    audio, sr = read_audio(uploaded_file)
    st.session_state.source_audio = audio
    st.session_state.source_sr = sr
    st.session_state.enhanced_audio = None
    st.session_state.enhanced_sr = None
    st.session_state.active_name = uploaded_file.name.rsplit(".", 1)[0]
    st.success("Audio loaded successfully. Ab Enhance Voice tab mein ja kar sound polish karein.")


def audio_wav_bytes(audio, sr):
    buffer = io.BytesIO()
    sf.write(buffer, audio, sr, format="WAV", subtype="PCM_16")
    return buffer.getvalue()


def save_current_recording():
    audio = st.session_state.enhanced_audio
    sr = st.session_state.enhanced_sr
    label = st.session_state.active_name
    if audio is None:
        audio = st.session_state.source_audio
        sr = st.session_state.source_sr
    if audio is None:
        st.warning("Pehle recording ya audio file add karein.")
        return
    st.session_state.recordings.append({
        "name": f"{label} - {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
        "audio": np.array(audio, dtype=np.float32).copy(),
        "sr": int(sr),
    })
    st.success("Recording My Recordings mein save ho gayi.")


# ------------------------------------------------------------
# HEADER
# ------------------------------------------------------------
st.markdown(
    """
    <div class="topline">
      <span>☰ &nbsp; YOUR PERSONAL AUDIO WORKSPACE</span>
      <span class="status-pill">● STUDIO READY</span>
    </div>
    <div class="brand">
      <div class="mic">🎙️</div>
      <h1>AI VOICE STUDIO PRO</h1>
      <p>YOUR VOICE&nbsp; • &nbsp;STUDIO QUALITY&nbsp; • &nbsp;YOUR CREATION</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Feature panels
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown('<div class="feature-card"><h3>🎙️ RECORD</h3><p>Capture your original voice</p></div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="feature-card purple"><h3>✨ ENHANCE</h3><p>Polish your vocal audio</p></div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="feature-card green"><h3>💾 EXPORT</h3><p>Download WAV or MP3</p></div>', unsafe_allow_html=True)

# ------------------------------------------------------------
# MAIN WORKSPACE
# ------------------------------------------------------------
record_tab, enhance_tab, effects_tab, library_tab = st.tabs(
    ["🎙️ Record", "✨ AI Enhance", "🎚️ Studio Effects", "💾 My Recordings"]
)

with record_tab:
    st.markdown('<div class="section-title">Your Recording Studio</div>', unsafe_allow_html=True)
    st.markdown('<p class="subtle">Record directly from your phone or upload an existing voice file.</p>', unsafe_allow_html=True)

    st.markdown("#### 🎤 Record your voice")
    recording = st.audio_input("Tap to start or stop recording")
    if recording is not None:
        if st.button("Use This Recording", key="use_recording", type="primary"):
            set_source(recording)

    st.markdown("---")
    st.markdown("#### 📁 Upload an audio file")
    uploaded = st.file_uploader(
        "Choose WAV, FLAC, OGG or another format supported by SoundFile",
        type=["wav", "flac", "ogg", "aiff", "aif"],
        key="audio_upload",
    )
    if uploaded is not None and st.button("Load Audio File", key="load_audio"):
        try:
            set_source(uploaded)
        except Exception as exc:
            st.error(f"File read nahi ho saki: {exc}. WAV ya FLAC file try karein.")

    if st.session_state.source_audio is not None:
        st.markdown("#### Current original recording")
        st.audio(audio_wav_bytes(st.session_state.source_audio, st.session_state.source_sr), format="audio/wav")
        if st.button("🗑️ Clear / Record Again", key="clear_source"):
            st.session_state.source_audio = None
            st.session_state.source_sr = None
            st.session_state.enhanced_audio = None
            st.session_state.enhanced_sr = None
            st.rerun()

with enhance_tab:
    st.markdown('<div class="section-title">AI Voice Enhancement</div>', unsafe_allow_html=True)
    st.markdown('<p class="subtle">Noise reduction aur voice tone controls se apni recording ko polish karein.</p>', unsafe_allow_html=True)

    if st.session_state.source_audio is None:
        st.info("Pehle Record tab mein voice record karein ya audio file upload karein.")
    else:
        st.markdown("#### Enhancement settings")
        noise_reduction = st.slider("Noise reduction", 0, 100, 55, 5, help="Background hiss aur unwanted noise kam karne ke liye.")
        bass_db = st.slider("Bass", -12, 12, 2, 1)
        treble_db = st.slider("Treble / Clarity", -12, 12, 3, 1)
        reverb_percent = st.slider("Studio reverb", 0, 60, 8, 1)
        compression_percent = st.slider("Vocal compression", 0, 100, 35, 5)

        if st.button("✨ Enhance My Voice", key="enhance_voice", type="primary"):
            try:
                with st.spinner("Your voice is being enhanced..."):
                    result = enhance_audio(
                        st.session_state.source_audio,
                        st.session_state.source_sr,
                        noise_reduction=noise_reduction,
                        bass_db=bass_db,
                        treble_db=treble_db,
                        reverb_percent=reverb_percent,
                        compression_percent=compression_percent,
                    )
                    if isinstance(result, tuple):
                        enhanced = result[0]
                        enhanced_sr = result[1] if len(result) > 1 else st.session_state.source_sr
                    else:
                        enhanced = result
                        enhanced_sr = st.session_state.source_sr
                    st.session_state.enhanced_audio = np.asarray(enhanced, dtype=np.float32)
                    st.session_state.enhanced_sr = int(enhanced_sr)
                st.success("Enhancement complete!")
            except TypeError:
                st.error("Aapke audio_engine.py mein enhancement settings ka function version match nahi kar raha. audio_engine.py ko compatible version se update karein.")
            except Exception as exc:
                st.error(f"Enhancement error: {exc}")

        if st.session_state.enhanced_audio is not None:
            st.markdown("#### Before and after")
            left, right = st.columns(2)
            with left:
                st.markdown("**Original voice**")
                st.audio(audio_wav_bytes(st.session_state.source_audio, st.session_state.source_sr), format="audio/wav")
            with right:
                st.markdown("**Enhanced voice**")
                st.audio(audio_wav_bytes(st.session_state.enhanced_audio, st.session_state.enhanced_sr), format="audio/wav")
            if st.button("💾 Save Enhanced Recording", key="save_enhanced"):
                save_current_recording()

with effects_tab:
    st.markdown('<div class="section-title">Studio Effects & Export</div>', unsafe_allow_html=True)
    st.markdown('<p class="subtle">Final audio ko preview karein aur studio file export karein.</p>', unsafe_allow_html=True)

    current_audio = st.session_state.enhanced_audio
    current_sr = st.session_state.enhanced_sr
    if current_audio is None:
        current_audio = st.session_state.source_audio
        current_sr = st.session_state.source_sr

    if current_audio is None:
        st.info("Studio Effects use karne ke liye pehle recording add karein.")
    else:
        st.markdown("#### 🎧 Studio preview")
        st.audio(audio_wav_bytes(current_audio, current_sr), format="audio/wav")
        st.markdown("#### Export your creation")
        wav_data = audio_wav_bytes(current_audio, current_sr)
        col_a, col_b = st.columns(2)
        with col_a:
            st.download_button(
                "⬇️ Download WAV",
                data=wav_data,
                file_name=f"{st.session_state.active_name}_studio.wav",
                mime="audio/wav",
                key="download_wav",
            )
        with col_b:
            try:
                mp3_data = to_mp3(current_audio, current_sr, bitrate=192)
                st.download_button(
                    "⬇️ Download MP3",
                    data=mp3_data,
                    file_name=f"{st.session_state.active_name}_studio.mp3",
                    mime="audio/mpeg",
                    key="download_mp3",
                )
            except Exception as exc:
                st.warning(f"MP3 export available nahi hua: {exc}. WAV export use kar sakte hain.")

        if st.button("💾 Save to My Recordings", key="save_from_export"):
            save_current_recording()

with library_tab:
    st.markdown('<div class="section-title">My Recordings</div>', unsafe_allow_html=True)
    st.markdown('<p class="subtle">Is session mein save ki hui recordings yahan milengi.</p>', unsafe_allow_html=True)

    if not st.session_state.recordings:
        st.info("Abhi koi recording save nahi hui. Record karein aur Save button dabayein.")
    else:
        for index, item in enumerate(st.session_state.recordings):
            with st.container(border=True):
                st.markdown(f"**🎵 {item['name']}**")
                st.audio(audio_wav_bytes(item["audio"], item["sr"]), format="audio/wav")
                a, b = st.columns(2)
                with a:
                    st.download_button(
                        "⬇️ Download WAV",
                        data=audio_wav_bytes(item["audio"], item["sr"]),
                        file_name=f"recording_{index + 1}.wav",
                        mime="audio/wav",
                        key=f"library_download_{index}",
                    )
                with b:
                    if st.button("🗑️ Delete", key=f"library_delete_{index}"):
                        st.session_state.recordings.pop(index)
                        st.rerun()

st.markdown(
    '<div class="small-note">AI VOICE STUDIO PRO &nbsp;•&nbsp; YOUR VOICE, YOUR CREATION</div>',
    unsafe_allow_html=True,
)
