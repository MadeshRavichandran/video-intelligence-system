import streamlit as st
import requests
import os
from dotenv import load_dotenv

load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Video Intelligence System",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-title {
        font-size: 2.2rem; font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .subtitle { color: #6b7280; font-size: 1rem; margin-bottom: 2rem; }
    .provider-badge {
        display: inline-block; border-radius: 20px; padding: 2px 10px;
        font-size: 0.75rem; font-weight: 600; margin: 2px;
    }
    .badge-free { background: #dcfce7; color: #166534; }
    .badge-paid { background: #fef9c3; color: #854d0e; }
    .section-header {
        font-size: 1rem; font-weight: 600; color: #374151;
        border-left: 3px solid #667eea; padding-left: 0.75rem;
        margin: 1.5rem 0 0.75rem;
    }
    .tag {
        display: inline-block; background: #ede9fe; color: #5b21b6;
        border-radius: 20px; padding: 2px 12px; font-size: 0.8rem; margin: 3px;
    }
    .insight-item {
        background: #f0fdf4; border-left: 3px solid #22c55e;
        padding: 0.6rem 1rem; border-radius: 0 8px 8px 0;
        margin-bottom: 8px; font-size: 0.9rem; color: #166534;
    }
    .cost-box {
        border-radius: 10px; padding: 0.75rem 1rem;
        font-size: 0.82rem; line-height: 1.6; margin-top: 0.5rem;
    }
    .cost-free { background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; }
    .cost-paid { background: #fffbeb; border: 1px solid #fde68a; color: #92400e; }
    .stButton > button {
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white; border: none; border-radius: 8px;
        padding: 0.5rem 2rem; font-weight: 600; width: 100%;
    }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Provider Settings")

    st.markdown("### 🎙️ Speech-to-Text (STT)")
    stt_provider = st.selectbox(
        "STT Engine",
        ["faster_whisper", "whisper_api"],
        format_func=lambda x: {
            "faster_whisper": "faster-whisper (FREE · Local)",
            "whisper_api":    "OpenAI Whisper API (Paid · Fast)",
        }[x]
    )

    if stt_provider == "faster_whisper":
        st.markdown('<div class="cost-box cost-free">✅ <b>Free</b> — runs on your machine.<br>First use downloads the model (~150 MB). Cached after that.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="cost-box cost-paid">💳 <b>Paid</b> — ~$0.006 / minute of audio.<br>Requires <code>OPENAI_API_KEY</code> in .env</div>', unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("### 🤖 LLM (Summarization)")
    llm_provider = st.selectbox(
        "LLM Provider",
        ["gemini", "openai"],
        format_func=lambda x: {
            "gemini": "Google Gemini 1.5 Flash (FREE tier)",
            "openai": "OpenAI GPT-4o-mini (Paid)",
        }[x]
    )

    if llm_provider == "gemini":
        st.markdown('<div class="cost-box cost-free">✅ <b>Free tier</b> — generous limits.<br>Requires <code>GEMINI_API_KEY</code> in .env</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="cost-box cost-paid">💳 <b>Paid</b> — ~$0.15 / 1M input tokens.<br>Requires <code>OPENAI_API_KEY</code> in .env</div>', unsafe_allow_html=True)

    st.markdown("---")

    # Recommended combo callout
    if stt_provider == "faster_whisper" and llm_provider == "gemini":
        st.success("🎉 **100% Free combo!**\nNo API keys needed for STT. Only Gemini key required.")
    elif stt_provider == "faster_whisper":
        st.info("💡 Free STT + Paid LLM\nOnly GPT costs apply.")
    elif llm_provider == "gemini":
        st.info("💡 Paid STT + Free LLM\nOnly Whisper API costs apply.")
    else:
        st.warning("⚠️ Both providers are paid.\nConsider switching STT to faster-whisper (free).")

    st.markdown("---")
    st.markdown("### 📋 Pipeline")
    for i, s in enumerate([
        "Upload video/audio or YouTube URL",
        "Audio extracted from video if needed",
        "STT: transcript generated",
        "LLM: summary + insights + sentiment",
        "Results displayed below",
    ], 1):
        st.markdown(f"**{i}.** {s}")


# ── Header ───────────────────────────────────────────────────────────────────
st.markdown('<div class="main-title">🎬 Video Intelligence System</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Transform long videos into structured, actionable insights using AI</div>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["📁 Upload File", "🔗 YouTube URL", "📖 About"])


def show_results(result: dict):
    r = result
    st.markdown("---")
    st.markdown(f"## 📊 Results: *{r['title']}*")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("📝 Words", f"{r['word_count']:,}")
    c2.metric("🏷️ Category", r.get("content_category", "N/A"))
    c3.metric("🎙️ STT", "faster-whisper" if r.get("stt_provider") == "faster_whisper" else "Whisper API")
    c4.metric("🤖 LLM", "Gemini Flash" if r.get("llm_provider") == "gemini" else "GPT-4o-mini")
    sv = r.get("sentiment", "")
    icon = "🟢" if "positive" in sv.lower() else ("🔴" if "negative" in sv.lower() else "🟡")
    c5.metric(f"{icon} Sentiment", sv.split(".")[0][:24] if sv else "N/A")

    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.markdown('<div class="section-header">📝 Summary</div>', unsafe_allow_html=True)
        st.write(r.get("summary", "No summary available."))

        st.markdown('<div class="section-header">💡 Key Insights</div>', unsafe_allow_html=True)
        insights = r.get("key_insights", [])
        if isinstance(insights, list):
            for ins in insights:
                if ins.strip():
                    st.markdown(f'<div class="insight-item">💡 {ins}</div>', unsafe_allow_html=True)
        else:
            st.write(insights)

        st.markdown('<div class="section-header">🎯 Target Audience</div>', unsafe_allow_html=True)
        st.write(r.get("target_audience", "N/A"))

    with col_right:
        st.markdown('<div class="section-header">🏷️ Key Topics</div>', unsafe_allow_html=True)
        topics = r.get("key_topics", [])
        if isinstance(topics, list):
            st.markdown("".join(f'<span class="tag">{t}</span>' for t in topics if t.strip()), unsafe_allow_html=True)
        else:
            st.write(topics)

        st.markdown('<div class="section-header">😊 Sentiment Detail</div>', unsafe_allow_html=True)
        st.write(r.get("sentiment", "N/A"))

    with st.expander("📜 Full Transcript", expanded=False):
        st.text_area("", r.get("transcript", ""), height=300)

    st.download_button(
        "⬇️ Download Transcript",
        data=r.get("transcript", ""),
        file_name=f"{r['title']}_transcript.txt",
        mime="text/plain"
    )


# ── Tab 1: File Upload ────────────────────────────────────────────────────────
with tab1:
    st.markdown("#### Upload a video or audio file")
    uploaded_file = st.file_uploader(
        "Supported: MP4, MKV, AVI, MOV, MP3, WAV, M4A, WEBM, FLAC",
        type=["mp4","mkv","avi","mov","mp3","wav","m4a","webm","flac"]
    )
    if uploaded_file:
        c1, c2, c3 = st.columns(3)
        name = uploaded_file.name
        c1.metric("File", name[:22] + "..." if len(name) > 22 else name)
        c2.metric("Size", f"{uploaded_file.size / (1024*1024):.1f} MB")
        c3.metric("STT + LLM", f"{'fw' if stt_provider=='faster_whisper' else 'whisper'} + {'gemini' if llm_provider=='gemini' else 'gpt'}")

        if st.button("🚀 Analyze Video", key="upload_btn"):
            with st.spinner("Transcribing & analyzing..."):
                try:
                    resp = requests.post(
                        f"{BACKEND_URL}/analyze/upload",
                        files={"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)},
                        data={"stt_provider": stt_provider, "llm_provider": llm_provider},
                        timeout=600
                    )
                    if resp.status_code == 200:
                        st.session_state["result"] = resp.json()
                        st.success("✅ Done!")
                    else:
                        st.error(f"Error {resp.status_code}: {resp.json().get('detail', 'Unknown error')}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to backend. Run:\n```\ncd backend && uvicorn main:app --reload\n```")
                except Exception as e:
                    st.error(f"Unexpected error: {e}")

# ── Tab 2: YouTube URL ────────────────────────────────────────────────────────
with tab2:
    st.markdown("#### Paste a YouTube video URL")
    yt_url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...")
    if yt_url:
        if st.button("🚀 Analyze YouTube Video", key="yt_btn"):
            with st.spinner("Downloading & processing..."):
                try:
                    resp = requests.post(
                        f"{BACKEND_URL}/analyze/youtube",
                        json={"url": yt_url, "stt_provider": stt_provider, "llm_provider": llm_provider},
                        timeout=600
                    )
                    if resp.status_code == 200:
                        st.session_state["result"] = resp.json()
                        st.success("✅ Done!")
                    else:
                        st.error(f"Error {resp.status_code}: {resp.json().get('detail', 'Unknown error')}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to backend.")
                except Exception as e:
                    st.error(f"Unexpected error: {e}")

# ── Tab 3: About ─────────────────────────────────────────────────────────────
with tab3:
    st.markdown("""
    ## About This System

    ### 🏗️ Architecture
    | Component | Options | Cost |
    |-----------|---------|------|
    | Speech-to-Text | OpenAI Whisper API | ~$0.006/min |
    | Speech-to-Text | faster-whisper (local) | **Free** |
    | Summarization | Google Gemini 1.5 Flash | **Free tier** |
    | Summarization | OpenAI GPT-4o-mini | ~$0.15/1M tokens |
    | Backend | FastAPI + Uvicorn | — |
    | Frontend | Streamlit | — |
    | YouTube | yt-dlp | — |

    ### 💡 Recommended Free Setup
    Use **faster-whisper** (STT) + **Gemini** (LLM) — only a free Gemini API key needed.

    ### 📊 Output Fields
    Summary · Key Topics · Key Insights · Sentiment · Target Audience · Content Category · Full Transcript
    """)

# ── Results ───────────────────────────────────────────────────────────────────
if "result" in st.session_state:
    show_results(st.session_state["result"])
