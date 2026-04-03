# 🎬 Video Intelligence System

AI-powered pipeline that transforms video/audio content into structured insights using Whisper + GPT/Gemini.

---

## 🏗️ System Architecture

```
Video/Audio Input ──► Whisper STT ──► LLM Analysis ──► Streamlit UI
      │                                     │
  (Upload / YouTube URL)          (OpenAI GPT or Gemini)
```

---

## 📁 Project Structure

```
video_intelligence/
├── backend/
│   └── main.py            # FastAPI backend (REST API)
├── frontend/
│   └── app.py             # Streamlit frontend UI
├── utils/
│   ├── transcriber.py     # Whisper STT + audio/video extraction
│   └── analyzer.py        # LLM summarization & sentiment analysis
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚙️ Setup Instructions

### 1. Prerequisites
- Python 3.10+
- `ffmpeg` installed on your system:
  - **Ubuntu/Debian**: `sudo apt install ffmpeg`
  - **Mac**: `brew install ffmpeg`
  - **Windows**: Download from https://ffmpeg.org/download.html

### 2. Clone & Install Dependencies
```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate       # On Windows: venv\Scripts\activate

# Install packages
pip install -r requirements.txt
```

### 3. Configure API Keys
```bash
cp .env.example .env
```

Edit `.env` and fill in your keys:
```
OPENAI_API_KEY=sk-...        # Required for Whisper STT + GPT
GEMINI_API_KEY=AIza...       # Required only if using Gemini
BACKEND_URL=http://localhost:8000
```

---

## 🚀 Running the Application

You need **two terminals** running simultaneously.

### Terminal 1 — Start FastAPI Backend
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at: http://localhost:8000
API docs (Swagger UI): http://localhost:8000/docs

### Terminal 2 — Start Streamlit Frontend
```bash
cd frontend
streamlit run app.py
```

Frontend will open at: http://localhost:8501

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| GET | `/health` | Health status |
| POST | `/analyze/upload` | Analyze uploaded video/audio file |
| POST | `/analyze/youtube` | Analyze YouTube video by URL |

### Example: Upload via curl
```bash
curl -X POST "http://localhost:8000/analyze/upload" \
  -F "file=@your_video.mp4" \
  -F "llm_provider=openai"
```

### Example: YouTube via curl
```bash
curl -X POST "http://localhost:8000/analyze/youtube" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://youtube.com/watch?v=...", "llm_provider": "gemini"}'
```

---

## 📊 Output Fields

| Field | Description |
|-------|-------------|
| `title` | Video title |
| `transcript` | Full speech-to-text transcript |
| `word_count` | Total words in transcript |
| `summary` | 3–5 sentence summary |
| `key_topics` | List of main topics |
| `key_insights` | Actionable insights |
| `sentiment` | Positive / Neutral / Negative + explanation |
| `target_audience` | Who the content is for |
| `content_category` | Education, Tutorial, News, etc. |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| Speech-to-Text | OpenAI Whisper API (`whisper-1`) |
| Summarization | OpenAI GPT-4o-mini / Google Gemini 1.5 Flash |
| Backend | FastAPI + Uvicorn |
| Frontend | Streamlit |
| YouTube Download | yt-dlp |
| Audio Extraction | pydub + ffmpeg |

---

## 📌 Supported Input Formats

**Video:** MP4, MKV, AVI, MOV, WEBM  
**Audio:** MP3, WAV, M4A, FLAC  
**URLs:** Any public YouTube video

---

## 🔧 Troubleshooting

**"Cannot connect to backend"** → Make sure FastAPI is running on port 8000.

**"ffmpeg not found"** → Install ffmpeg (see Prerequisites above).

**"Whisper API error"** → Verify `OPENAI_API_KEY` is set correctly in `.env`.

**YouTube download fails** → Some videos are region-locked or age-restricted. Try another video.

**Large video files** → Whisper has a 25MB file size limit. For larger files, the audio is extracted first which reduces file size significantly.
