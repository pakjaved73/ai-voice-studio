import io
import streamlit as st
import soundfile as sf
import numpy as np
from audio_engine import enhance_audio, to_mp3

st.set_page_config(page_title="AI Voice Studio", page_icon="🎙️", layout="wide")

st.markdown(""" <style> .stApp {background: radial-gradient(circle at top, #101d49 0%, #050914 48%, #030611 100%); color:#f5f7ff;} section[data-testid="stSidebar"] {background:#080f25;} div.stButton > button, div.stDownloadButton > button { border-radius:14px; border:1px solid #287cff; min-height:3rem; background:linear-gradient(110deg,#087bff,#6c2bff); color:white; font-weight:700; } .stAudio {border-radius:14px;} div[data-testid="stMetric"] {background:#0d1938;padding:12px;border-radius:12px;} </style> """, unsafe_allow_html=True)

if "recordings" not in st.session_state:
    st.session_state.recordings = []

st.markdown("<h1 style='text-align:center;color:#39c8ff'>〰️ AI VOICE STUDIO</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;color:#dce6ff'>YOUR VOICE. PROFESSIONAL SOUND.</p>", unsafe_allow_html=True)
st.markdown("---")

with st.sidebar:
    st.header("🎛️ Studio Settings")
    preset = st.selectbox("Choose your style", ["Soft Naat / Hamd", "Song / Singing", "Poetry / Voice", "Custom"])
    st.caption("Effects are adjustable. Keep reverb natural for clear vocals.")
    noise = st.checkbox("Noise reduction", value=True)
    reverb = st.slider("Studio reverb", 0, 50, 12, format="%d%%")
    bass = st.slider("Bass", -6, 6, 0, format="%d dB")
    treble = st.slider("Treble", -6, 6, 1, format="%d dB")
    compression = st.slider("Compression", 0, 100, 35, format="%d%%")
    st.caption("Tip: record in a quiet room and keep the phone 15–20 cm away.")

tabs = st.tabs(["🎙️ Record", "✨ Enhance Voice", "🎚️ Studio Effects", "💾 My Recordings"])

with tabs[0]:
    st.subheader("My Recording Studio")
    st.success("Ready to record")
    st.write("Android par microphone permission allow karein.")
    recorded = st.audio_input("Record your voice")
    uploaded = st.file_uploader("Or upload an existing recording", type=["wav", "mp3", "m4a", "ogg", "flac"])
    source = recorded if recorded is not None else uploaded
    if source is not None:
        raw_bytes = source.getvalue()
        st.audio(raw_bytes)
        st.session_state["source_bytes"] = raw_bytes
        st.session_state["source_name"] = getattr(source, "name", "My_Recording.wav")
        st.info("Recording ready. Open the Enhance Voice tab to process it.")

with tabs[1]:
    st.subheader("AI Voice Enhancement")
    if "source_bytes" not in st.session_state:
        st.warning("Please record or upload your voice in the Record tab first.")
    else:
        if st.button("✨ Enhance Now", use_container_width=True):
            try:
                audio, sr = sf.read(io.BytesIO(st.session_state.source_bytes), dtype="float32", always_2d=True)
                enhanced = enhance_audio(
                    audio, sr, noise_reduction=noise, reverb_percent=reverb,
                    bass_db=bass, treble_db=treble, compression_percent=compression
                )
                out = io.BytesIO()
                sf.write(out, enhanced, sr, format="WAV", subtype="PCM_16")
                st.session_state["enhanced_bytes"] = out.getvalue()
                st.session_state["enhanced_name"] = "AI_Voice_Studio_Enhanced.wav"
                st.success("Enhancement complete. Listen to the result below.")
            except Exception as e:
                st.error(f"Could not process this audio: {e}")
                st.info("Try uploading a WAV recording, or install the listed audio dependencies.")

        if "enhanced_bytes" in st.session_state:
            left, right = st.columns(2)
            with left:
                st.markdown("**Original Voice**")
                st.audio(st.session_state.source_bytes)
            with right:
                st.markdown("**Enhanced Voice**")
                st.audio(st.session_state.enhanced_bytes)
            st.download_button("⬇️ Download WAV", st.session_state.enhanced_bytes,
                               file_name=st.session_state.enhanced_name, mime="audio/wav",
                               use_container_width=True)
            try:
                mp3_bytes = to_mp3(st.session_state.enhanced_bytes)
                st.download_button("⬇️ Download MP3", mp3_bytes,
                                   file_name="AI_Voice_Studio_Enhanced.mp3",
                                   mime="audio/mpeg", use_container_width=True)
            except Exception:
                st.caption("MP3 export needs FFmpeg. WAV export is available now.")
            if st.button("💾 Save to My Recordings", use_container_width=True):
                st.session_state.recordings.append({
                    "name": st.session_state.get("source_name", "Recording"),
                    "audio": st.session_state.enhanced_bytes
                })
                st.success("Added to this session's My Recordings list. Download it to keep it permanently.")

with tabs[2]:
    st.subheader("Studio Effects")
    st.write("Choose a preset in the sidebar, then adjust the controls.")
    st.markdown(""" - **Soft Naat / Hamd:** gentle reverb, clear and natural voice. - **Song / Singing:** balanced bass and treble, controlled dynamics. - **Poetry / Voice:** low reverb for clear spoken words. - **Custom:** adjust every effect yourself. """)
    if preset == "Soft Naat / Hamd":
        st.info("Suggested: reverb 8–18%, compression 25–40%, bass and treble close to 0 dB.")
    elif preset == "Song / Singing":
        st.info("Suggested: reverb 10–22%, compression 35–55%, adjust EQ to your voice.")
    elif preset == "Poetry / Voice":
        st.info("Suggested: reverb 0–8%, compression 20–35%, prioritize clarity.")
    else:
        st.info("Custom mode: your sidebar settings will be used.")

with tabs[3]:
    st.subheader("My Recordings")
    st.caption("This list is kept for the current browser session. Download files to your phone for permanent storage.")
    if not st.session_state.recordings:
        st.info("Your saved recordings will appear here after enhancement.")
    for i, item in enumerate(reversed(st.session_state.recordings)):
        with st.container(border=True):
            st.write(f"🎵 {item['name']}")
            st.audio(item["audio"], format="audio/wav")
            st.download_button("Download recording", item["audio"],
                               file_name=f"Studio_Recording_{len(st.session_state.recordings)-i}.wav",
                               mime="audio/wav", key=f"download_{i}")

st.markdown("---")
st.caption("AI Voice Studio • Keep your original recording safe. Enhancement changes audio processing, not your vocal identity.")
