
import io
import streamlit as st
import soundfile as sf
import numpy as np
from audio_engine import enhance_audio, to_mp3

st.set_page_config(
    page_title="AI Voice Studio",
    page_icon="🎙️",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: radial-gradient(circle at top, #101d49 0%,
    #050914 48%, #030611 100%);
    color:#f5f7ff;
}
section[data-testid="stSidebar"] {
    background:#080f25;
}
div.stButton > button,
div.stDownloadButton > button {
    border-radius:14px;
    border:1px solid #287cff;
    min-height:3rem;
    background:linear-gradient(110deg,#087bff,#6c2bff);
    color:white;
    font-weight:700;
}
.stAudio {
    border-radius:14px;
}
</style>
""", unsafe_allow_html=True)

# Session initialization
if "recordings" not in st.session_state:
    st.session_state.recordings = []

if "recorder_key" not in st.session_state:
    st.session_state.recorder_key = 0

if "upload_key" not in st.session_state:
    st.session_state.upload_key = 0

st.markdown(
    "<h1 style='text-align:center;color:#39c8ff'>"
    "〰️ AI VOICE STUDIO</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center;color:#dce6ff'>"
    "YOUR VOICE. PROFESSIONAL SOUND.</p>",
    unsafe_allow_html=True
)

st.markdown("---")

# Sidebar settings
with st.sidebar:
    st.header("🎛️ Studio Settings")

    preset = st.selectbox(
        "Choose your style",
        ["Soft Naat / Hamd", "Song / Singing",
         "Poetry / Voice", "Custom"]
    )

    st.caption("Keep reverb natural for clear vocals.")

    noise = st.checkbox("Noise reduction", value=True)
    reverb = st.slider("Studio reverb", 0, 50, 12)
    bass = st.slider("Bass", -6, 6, 0)
    treble = st.slider("Treble", -6, 6, 1)
    compression = st.slider("Compression", 0, 100, 35)

    st.caption("Keep your phone 15–20 cm away.")

tabs = st.tabs([
    "🎙️ Record",
    "✨ Enhance Voice",
    "🎚️ Studio Effects",
    "💾 My Recordings"
])

# RECORD TAB
with tabs[0]:

    st.subheader("My Recording Studio")

    st.success("Ready to record")

    st.write("Allow microphone permission on Android.")

    recorded = st.audio_input(
        "Record your voice",
        key=f"recorder_{st.session_state.recorder_key}"
    )

    uploaded = st.file_uploader(
        "Or upload an existing recording",
        type=["wav", "mp3", "m4a", "ogg", "flac"],
        key=f"upload_{st.session_state.upload_key}"
    )

    source = recorded if recorded is not None else uploaded

    if source is not None:

        raw_bytes = source.getvalue()

        # Clear old enhancement if a new recording is selected
        if st.session_state.get("source_bytes") != raw_bytes:
            st.session_state.pop("enhanced_bytes", None)
            st.session_state.pop("enhanced_name", None)

        st.session_state.source_bytes = raw_bytes

        st.session_state.source_name = getattr(
            source, "name", "My_Recording.wav"
        )

        st.success("Recording ready!")

        st.write("🎧 Listen to your recording:")

        st.audio(raw_bytes)

        if st.button(
            "🗑️ DELETE RECORDING & RECORD AGAIN",
            use_container_width=True,
            type="primary"
        ):
            st.session_state.pop("source_bytes", None)
            st.session_state.pop("source_name", None)
            st.session_state.pop("enhanced_bytes", None)
            st.session_state.pop("enhanced_name", None)

            st.session_state.recorder_key += 1
            st.session_state.upload_key += 1

            st.rerun()

        st.info("Open Enhance Voice tab when you are satisfied.")

    else:
        st.info("🎙️ Record your voice or upload an audio file.")

# ENHANCE VOICE TAB
with tabs[1]:

    st.subheader("AI Voice Enhancement")

    if "source_bytes" not in st.session_state:

        st.warning("Please record or upload your voice first.")

    else:

        if st.button(
            "✨ ENHANCE NOW",
            use_container_width=True
        ):

            try:

                audio, sr = sf.read(
                    io.BytesIO(st.session_state.source_bytes),
                    dtype="float32",
                    always_2d=True
                )

                enhanced = enhance_audio(
                    audio,
                    sr,
                    noise_reduction=noise,
                    reverb_percent=reverb,
                    bass_db=bass,
                    treble_db=treble,
                    compression_percent=compression
                )

                out = io.BytesIO()

                sf.write(
                    out,
                    enhanced,
                    sr,
                    format="WAV",
                    subtype="PCM_16"
                )

                st.session_state.enhanced_bytes = out.getvalue()

                st.session_state.enhanced_name = (
                    "AI_Voice_Studio_Enhanced.wav"
                )

                st.success("Professional enhancement complete!")

            except Exception as e:

                st.error(f"Audio processing error: {e}")

        if "enhanced_bytes" in st.session_state:

            left, right = st.columns(2)

            with left:
                st.markdown("**Original Voice**")
                st.audio(st.session_state.source_bytes)

            with right:
                st.markdown("**Enhanced Professional Voice**")
                st.audio(st.session_state.enhanced_bytes)

            st.download_button(
                "⬇️ Download WAV",
                st.session_state.enhanced_bytes,
                file_name=st.session_state.enhanced_name,
                mime="audio/wav",
                use_container_width=True
            )

            try:

                mp3_bytes = to_mp3(
                    st.session_state.enhanced_bytes
                )

                st.download_button(
                    "⬇️ Download MP3",
                    mp3_bytes,
                    file_name="AI_Voice_Studio_Enhanced.mp3",
                    mime="audio/mpeg",
                    use_container_width=True
                )

            except Exception:
                st.caption("MP3 export needs FFmpeg. WAV is available.")

            if st.button(
                "💾 SAVE TO MY RECORDINGS",
                use_container_width=True
            ):

                st.session_state.recordings.append({
                    "name": st.session_state.get(
                        "source_name", "Recording"
                    ),
                    "audio": st.session_state.enhanced_bytes
                })

                st.success("Recording saved!")

            if st.button(
                "🗑️ DELETE ENHANCED AUDIO",
                use_container_width=True
            ):

                st.session_state.pop("enhanced_bytes", None)
                st.session_state.pop("enhanced_name", None)

                st.success("Enhanced audio deleted!")
                st.rerun()

# STUDIO EFFECTS TAB
with tabs[2]:

    st.subheader("Studio Effects")

    st.write("Choose your preferred voice style.")

    st.markdown("""
    - **Soft Naat / Hamd:** Natural, gentle reverb.
    - **Song / Singing:** Balanced bass and treble.
    - **Poetry / Voice:** Clear spoken voice.
    - **Custom:** Adjust studio effects yourself.
    """)

    if preset == "Soft Naat / Hamd":
        st.info("Suggested: Reverb 8–18%, compression 25–40%.")

    elif preset == "Song / Singing":
        st.info("Suggested: Reverb 10–22%, compression 35–55%.")

    elif preset == "Poetry / Voice":
        st.info("Suggested: Reverb 0–8%, compression 20–35%.")

    else:
        st.info("Custom mode: Your settings will be used.")

# MY RECORDINGS TAB
with tabs[3]:

    st.subheader("My Recordings")

    st.caption(
        "Saved recordings remain in the current browser session. "
        "Download them to keep permanently."
    )

    if not st.session_state.recordings:

        st.info("No saved recordings yet.")

    else:

        if st.button(
            "🗑️ DELETE ALL SAVED RECORDINGS",
            use_container_width=True
        ):

            st.session_state.recordings = []
            st.success("All saved recordings deleted!")
            st.rerun()

        for i in range(len(st.session_state.recordings) - 1, -1, -1):

            item = st.session_state.recordings[i]

            with st.container(border=True):

                st.write(f"🎵 {item['name']}")

                st.audio(item["audio"], format="audio/wav")

                st.download_button(
                    "⬇️ Download Recording",
                    item["audio"],
                    file_name=f"Studio_Recording_{i+1}.wav",
                    mime="audio/wav",
                    key=f"download_{i}"
                )

                if st.button(
                    "🗑️ Delete This Recording",
                    key=f"delete_saved_{i}",
                    use_container_width=True
                ):

                    st.session_state.recordings.pop(i)
                    st.success("Recording deleted!")
                    st.rerun()

st.markdown("---")

st.caption(
    "AI Voice Studio • Your Voice. Professional Sound."
)
