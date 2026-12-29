import io
import uuid

import numpy as np
import soundfile as sf
import streamlit as st

from audio_engine import enhance_audio, to_mp3


# ---------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------
st.set_page_config(
    page_title="AI Voice Studio PRO",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------
# MODERN STUDIO DESIGN
# ---------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background:
          radial-gradient(ellipse at 15% 0%, rgba(33, 91, 190, .28), transparent 38%),
          radial-gradient(ellipse at 90% 12%, rgba(112, 48, 190, .22), transparent 35%),
          linear-gradient(145deg, #070d1d 0%, #090f20 52%, #050914 100%);
        color: #f4f7ff;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0c1730 0%, #080e1e 100%);
        border-right: 1px solid rgba(100, 150, 255, .16);
    }

    [data-testid="stHeader"] {
        background: rgba(5, 9, 20, .55);
    }

    .hero {
        padding: 26px 24px 22px 24px;
        border: 1px solid rgba(91, 143, 255, .28);
        border-radius: 22px;
        background: linear-gradient(120deg, rgba(14, 38, 83, .92), rgba(45, 22, 86, .82));
        box-shadow: 0 18px 55px rgba(0, 0, 0, .22);
        margin-bottom: 18px;
    }

    .hero-title {
        color: #62d5ff;
        font-size: clamp(27px, 4vw, 42px);
        font-weight: 800;
        letter-spacing: 1.5px;
        margin: 0;
        text-align: center;
    }

    .hero-subtitle {
        color: #d6e4ff;
        text-align: center;
        font-size: 13px;
        letter-spacing: 2px;
        margin-top: 8px;
    }

    .mini-card {
        background: rgba(18, 31, 59, .78);
        border: 1px solid rgba(104, 153, 255, .20);
        border-radius: 16px;
        padding: 15px 16px;
        min-height: 95px;
    }

    .mini-card .big {
        color: #70d8ff;
        font-size: 22px;
        font-weight: 800;
    }

    .mini-card .small {
        color: #b8c8e8;
        font-size: 12px;
        margin-top: 4px;
    }

    .section-title {
        color: #eaf2ff;
        font-weight: 750;
        font-size: 20px;
        margin: 4px 0 10px 0;
    }

    div.stButton > button,
    div.stDownloadButton > button {
        border: 1px solid rgba(111, 174, 255, .55);
        border-radius: 13px;
        min-height: 2.85rem;
        background: linear-gradient(105deg, #087bff, #7138e8);
        color: white;
        font-weight: 700;
        transition: .2s ease;
    }

    div.stButton > button:hover,
    div.stDownloadButton > button:hover {
        border-color: #8ee5ff;
        filter: brightness(1.12);
        color: white;
    }

    div[data-testid="stAudio"] {
        border-radius: 14px;
        overflow: hidden;
    }

    div[data-testid="stFileUploader"] {
        border: 1px dashed rgba(105, 164, 255, .45);
        border-radius: 14px;
        padding: 8px;
        background: rgba(12, 25, 50, .35);
    }

    div[data-testid="stTabs"] button {
        font-weight: 650;
    }

    .muted {
        color: #aebfdf;
        font-size: 13px;
    }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------
defaults = {
    "recordings": [],
    "recorder_key": 0,
    "upload_key": 0,
    "source_bytes": None,
    "source_name": None,
    "enhanced_bytes": None,
    "enhanced_name": None,
    "processing_signature": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def clear_current_audio():
    """Clear the current source and processed audio, then reset widgets."""
    st.session_state.source_bytes = None
    st.session_state.source_name = None
    st.session_state.enhanced_bytes = None
    st.session_state.enhanced_name = None
    st.session_state.processing_signature = None
    st.session_state.recorder_key += 1
    st.session_state.upload_key += 1


def read_audio_file(audio_bytes):
    """
    Read WAV/FLAC/OGG directly with SoundFile.
    If the format is not supported by SoundFile, try pydub/FFmpeg.
    Returns float32 audio in shape (samples, channels), plus sample rate.
    """
    try:
        audio, sample_rate = sf.read(
            io.BytesIO(audio_bytes),
            dtype="float32",
            always_2d=True,
        )
        return audio, sample_rate
    except Exception as soundfile_error:
        try:
            from pydub import AudioSegment

            segment = AudioSegment.from_file(io.BytesIO(audio_bytes))
            sample_rate = segment.frame_rate
            channels = segment.channels
            sample_width = segment.sample_width

            samples = np.array(segment.get_array_of_samples())

            if sample_width == 1:
                samples = (samples.astype(np.float32) - 128.0) / 128.0
            else:
                max_value = float(1 << (8 * sample_width - 1))
                samples = samples.astype(np.float32) / max_value

            audio = samples.reshape((-1, channels))
            return audio.astype(np.float32), sample_rate

        except Exception as decode_error:
            raise ValueError(
                "Audio file read nahi ho saki. WAV/FLAC/OGG try karein. "
                "MP3/M4A ke liye FFmpeg aur pydub required ho sakte hain. "
                f"Details: {decode_error or soundfile_error}"
            )


def make_wav_bytes(audio, sample_rate):
    """Convert processed float audio into a downloadable PCM WAV file."""
    audio = np.asarray(audio, dtype=np.float32)
    audio = np.nan_to_num(audio, nan=0.0, posinf=1.0, neginf=-1.0)
    audio = np.clip(audio, -1.0, 1.0)

    output = io.BytesIO()
    sf.write(
        output,
        audio,
        sample_rate,
        format="WAV",
        subtype="PCM_16",
    )
    return output.getvalue()


def friendly_size(byte_count):
    if byte_count < 1024 * 1024:
        return f"{byte_count / 1024:.0f} KB"
    return f"{byte_count / (1024 * 1024):.1f} MB"


# ---------------------------------------------------------
# SIDEBAR / STUDIO CONTROLS
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("## 🎛️ Studio Console")
    st.caption("Fine-tune your vocal sound")

    preset = st.selectbox(
        "🎼 Voice preset",
        [
            "Soft Naat / Hamd",
            "Song / Singing",
            "Poetry / Voice",
            "Podcast / Speech",
            "Custom Studio",
        ],
    )

    preset_defaults = {
        "Soft Naat / Hamd": (True, 14, 0, 1, 32),
        "Song / Singing": (True, 18, 2, 2, 48),
        "Poetry / Voice": (True, 5, 0, 2, 28),
        "Podcast / Speech": (True, 3, 0, 3, 38),
        "Custom Studio": (True, 12, 0, 1, 35),
    }

    default_noise, default_reverb, default_bass, default_treble, default_compression = (
        preset_defaults[preset]
    )

    noise_reduction = st.checkbox("🔇 Noise reduction", value=default_noise)
    reverb = st.slider("🌌 Studio reverb", 0, 50, default_reverb)
    bass = st.slider("低 Bass", -6, 6, default_bass)
    treble = st.slider("✨ Treble", -6, 6, default_treble)
    compression = st.slider("🎚️ Compression", 0, 100, default_compression)

    st.markdown("---")
    st.caption("🎙️ Recording tip")
    st.info(
        "Phone ko munh se 15–20 cm door rakhein. "
        "Quiet room mein record karein aur microphone ko cover na karein."
    )


# ---------------------------------------------------------
# HERO HEADER
# ---------------------------------------------------------
st.markdown(
    """
    <div class="hero">
      <p class="hero-title">🎙️ AI VOICE STUDIO PRO</p>
      <div class="hero-subtitle">YOUR VOICE • STUDIO QUALITY • YOUR CREATION</div>
    </div>
    """,
    unsafe_allow_html=True,
)

stat1, stat2, stat3 = st.columns(3)
with stat1:
    st.markdown(
        '<div class="mini-card"><div class="big">🎙️ RECORD</div>'
        '<div class="small">Capture your original voice</div></div>',
        unsafe_allow_html=True,
    )
with stat2:
    st.markdown(
        '<div class="mini-card"><div class="big">✨ ENHANCE</div>'
        '<div class="small">Polish your vocal audio</div></div>',
        unsafe_allow_html=True,
    )
with stat3:
    st.markdown(
        '<div class="mini-card"><div class="big">💾 EXPORT</div>'
        '<div class="small">Download WAV or MP3</div></div>',
        unsafe_allow_html=True,
    )

st.write("")


# ---------------------------------------------------------
# MAIN TABS
# ---------------------------------------------------------
record_tab, enhance_tab, effects_tab, library_tab = st.tabs(
    [
        "🎙️ Record",
        "✨ AI Enhance",
        "🎚️ Studio Effects",
        "💾 My Recordings",
    ]
)


# ---------------------------------------------------------
# RECORD TAB
# ---------------------------------------------------------
with record_tab:
    st.markdown('<div class="section-title">Your Recording Studio</div>', unsafe_allow_html=True)
    st.caption("Record directly from your phone or upload an existing voice file.")

    st.success("Studio ready — allow microphone access when your browser asks.")

    recorded_audio = st.audio_input(
        "Tap to record your voice",
        key=f"recorder_{st.session_state.recorder_key}",
    )

    uploaded_audio = st.file_uploader(
        "Or upload an audio file",
        type=["wav", "mp3", "m4a", "ogg", "flac"],
        key=f"upload_{st.session_state.upload_key}",
        help="WAV is recommended for best compatibility.",
    )

    selected_audio = recorded_audio if recorded_audio is not None else uploaded_audio

    if selected_audio is not None:
        new_bytes = selected_audio.getvalue()
        new_name = getattr(selected_audio, "name", None) or "My_Recording.wav"

        if st.session_state.source_bytes != new_bytes:
            st.session_state.source_bytes = new_bytes
            st.session_state.source_name = new_name
            st.session_state.enhanced_bytes = None
            st.session_state.enhanced_name = None
            st.session_state.processing_signature = None

        st.success("Audio is ready!")
        st.markdown("**🎧 Original recording**")
        st.audio(st.session_state.source_bytes)

        st.caption(
            f"File: {st.session_state.source_name} · "
            f"Size: {friendly_size(len(st.session_state.source_bytes))}"
        )

        if st.button(
            "🗑️ DELETE CURRENT AUDIO & RECORD AGAIN",
            type="primary",
            use_container_width=True,
            key="delete_current_audio",
        ):
            clear_current_audio()
            st.rerun()

        st.info("Next: open the AI Enhance tab and press ENHANCE VOICE.")
    else:
        st.info("No audio selected yet. Start a recording or upload a file.")

    if st.session_state.source_bytes is not None and selected_audio is None:
        st.caption("Your current audio is still available in this session.")


# ---------------------------------------------------------
# ENHANCE TAB
# ---------------------------------------------------------
with enhance_tab:
    st.markdown('<div class="section-title">AI Vocal Enhancement</div>', unsafe_allow_html=True)
    st.caption("Process your recording using the settings in Studio Console.")

    if st.session_state.source_bytes is None:
        st.warning("Please record or upload your voice in the Record tab first.")
    else:
        st.write(f"**Selected audio:** {st.session_state.source_name}")

        if st.button(
            "✨ ENHANCE VOICE NOW",
            type="primary",
            use_container_width=True,
            key="enhance_voice",
        ):
            try:
                with st.spinner("Enhancing your voice... please wait"):
                    audio, sample_rate = read_audio_file(st.session_state.source_bytes)

                    enhanced_audio = enhance_audio(
                        audio,
                        sample_rate,
                        noise_reduction=noise_reduction,
                        reverb_percent=reverb,
                        bass_db=bass,
                        treble_db=treble,
                        compression_percent=compression,
                    )

                    st.session_state.enhanced_bytes = make_wav_bytes(
                        enhanced_audio,
                        sample_rate,
                    )
                    st.session_state.enhanced_name = "AI_Voice_Studio_Enhanced.wav"
                    st.session_state.processing_signature = (
                        preset,
                        noise_reduction,
                        reverb,
                        bass,
                        treble,
                        compression,
                    )

                st.success("Voice enhancement completed!")

            except Exception as error:
                st.error(f"Audio processing error: {error}")
                st.info(
                    "Agar MP3/M4A file hai aur decode error aa raha hai, "
                    "WAV format mein upload karke try karein."
                )

        if st.session_state.enhanced_bytes is not None:
            st.markdown("---")
            original_col, enhanced_col = st.columns(2)

            with original_col:
                st.markdown("**🎧 ORIGINAL VOICE**")
                st.audio(st.session_state.source_bytes)

            with enhanced_col:
                st.markdown("**✨ ENHANCED VOICE**")
                st.audio(st.session_state.enhanced_bytes)

            st.download_button(
                "⬇️ DOWNLOAD ENHANCED WAV",
                data=st.session_state.enhanced_bytes,
                file_name=st.session_state.enhanced_name or "Enhanced_Voice.wav",
                mime="audio/wav",
                use_container_width=True,
                key="download_enhanced_wav",
            )

            try:
                mp3_data = to_mp3(st.session_state.enhanced_bytes)
                st.download_button(
                    "⬇️ DOWNLOAD ENHANCED MP3",
                    data=mp3_data,
                    file_name="AI_Voice_Studio_Enhanced.mp3",
                    mime="audio/mpeg",
                    use_container_width=True,
                    key="download_enhanced_mp3",
                )
            except Exception:
                st.warning("MP3 export unavailable. WAV download is ready.")

            if st.button(
                "💾 SAVE TO MY RECORDINGS",
                use_container_width=True,
                key="save_to_library",
            ):
                st.session_state.recordings.append(
                    {
                        "id": str(uuid.uuid4()),
                        "name": st.session_state.source_name or "My Recording",
                        "audio": st.session_state.enhanced_bytes,
                    }
                )
                st.success("Enhanced recording saved to this session's library.")

            if st.button(
                "🗑️ DELETE ENHANCED AUDIO",
                use_container_width=True,
                key="delete_enhanced_audio",
            ):
                st.session_state.enhanced_bytes = None
                st.session_state.enhanced_name = None
                st.session_state.processing_signature = None
                st.rerun()


# ---------------------------------------------------------
# STUDIO EFFECTS TAB
# ---------------------------------------------------------
with effects_tab:
    st.markdown('<div class="section-title">Choose Your Vocal Style</div>', unsafe_allow_html=True)

    effect_info = {
        "Soft Naat / Hamd": (
            "Gentle and natural vocal presentation.",
            "Try light reverb and moderate compression. Keep the words clear.",
        ),
        "Song / Singing": (
            "A fuller vocal sound for singing.",
            "Try moderate reverb and compression. Avoid excessive bass.",
        ),
        "Poetry / Voice": (
            "Clear and intimate spoken-word sound.",
            "Use low reverb and gentle compression.",
        ),
        "Podcast / Speech": (
            "Consistent and easy-to-understand speech.",
            "Use light reverb, noise reduction and moderate compression.",
        ),
        "Custom Studio": (
            "Create your own sound.",
            "Adjust the Studio Console sliders to your preference.",
        ),
    }

    description, suggestion = effect_info[preset]
    st.markdown(f"### 🎼 {preset}")
    st.write(description)
    st.info(suggestion)

    st.markdown("---")
    st.markdown("**Current processing settings**")
    settings_col1, settings_col2 = st.columns(2)

    with settings_col1:
        st.metric("Noise reduction", "ON" if noise_reduction else "OFF")
        st.metric("Studio reverb", f"{reverb}%")
        st.metric("Bass", f"{bass} dB")

    with settings_col2:
        st.metric("Treble", f"{treble} dB")
        st.metric("Compression", f"{compression}%")

    st.caption(
        "Note: Presets provide suggested starting settings. "
        "The actual processing is performed by your audio_engine.py module."
    )


# ---------------------------------------------------------
# RECORDING LIBRARY TAB
# ---------------------------------------------------------
with library_tab:
    st.markdown('<div class="section-title">My Recording Library</div>', unsafe_allow_html=True)
    st.caption(
        "Recordings are kept in the current Streamlit session. "
        "Download important files to keep them permanently."
    )

    if not st.session_state.recordings:
        st.info("Your library is empty. Enhance a recording and save it here.")
    else:
        st.write(f"**Saved recordings: {len(st.session_state.recordings)}**")

        if st.button(
            "🗑️ DELETE ALL SAVED RECORDINGS",
            use_container_width=True,
            key="delete_all_recordings",
        ):
            st.session_state.recordings = []
            st.success("All saved recordings deleted.")
            st.rerun()

        for item in reversed(st.session_state.recordings):
            with st.container(border=True):
                st.markdown(f"**🎵 {item['name']}**")
                st.audio(item["audio"], format="audio/wav")

                download_name = f"Studio_Recording_{item['id'][:8]}.wav"
                st.download_button(
                    "⬇️ DOWNLOAD RECORDING",
                    data=item["audio"],
                    file_name=download_name,
                    mime="audio/wav",
                    key=f"download_saved_{item['id']}",
                    use_container_width=True,
                )

                if st.button(
                    "🗑️ DELETE THIS RECORDING",
                    key=f"delete_saved_{item['id']}",
                    use_container_width=True,
                ):
                    st.session_state.recordings = [
                        saved
                        for saved in st.session_state.recordings
                        if saved["id"] != item["id"]
                    ]
                    st.rerun()


# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------
st.markdown("---")
st.markdown(
    """
    <div style="text-align:center; color:#9fb2d6; padding:8px 0 18px 0;">
      <b style="color:#68d8ff;">AI VOICE STUDIO PRO</b><br>
      Your Voice. Your Creativity. Professional Sound.
    </div>
    """,
    unsafe_allow_html=True,
)
