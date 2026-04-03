import os
import tempfile
import shutil
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

import sys
sys.path.append(str(Path(__file__).parent.parent))

from utils.transcriber import transcribe_audio, extract_audio_from_video, download_youtube_audio
from utils.analyzer import analyze_transcript

app = FastAPI(
    title="Video Intelligence API",
    description="AI-powered video summarization and sentiment analysis",
    version="1.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".flac"}
VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
ALL_EXTS = AUDIO_EXTS | VIDEO_EXTS


class YouTubeRequest(BaseModel):
    url: str
    stt_provider: str = "whisper_api"
    llm_provider: str = "gemini"


class AnalysisResponse(BaseModel):
    title: str
    transcript: str
    word_count: int
    summary: str
    key_topics: list
    key_insights: list
    sentiment: str
    target_audience: str
    content_category: str
    stt_provider: str
    llm_provider: str


@app.get("/")
def root():
    return {"message": "Video Intelligence API", "version": "1.1.0"}


@app.get("/health")
def health():
    return {"status": "ok"}


def _build_response(title, transcript, stt_provider, llm_provider) -> AnalysisResponse:
    analysis = analyze_transcript(transcript, provider=llm_provider)
    return AnalysisResponse(
        title=title,
        transcript=transcript,
        word_count=len(transcript.split()),
        stt_provider=stt_provider,
        llm_provider=llm_provider,
        **{k: v for k, v in analysis.items() if k != "raw"}
    )


@app.post("/analyze/upload", response_model=AnalysisResponse)
async def analyze_uploaded_file(
    file: UploadFile = File(...),
    stt_provider: str = Form("whisper_api"),
    llm_provider: str = Form("gemini"),
):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALL_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix}")

    tmpdir = tempfile.mkdtemp()
    try:
        file_path = os.path.join(tmpdir, file.filename)
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        audio_path = file_path if suffix in AUDIO_EXTS else extract_audio_from_video(file_path)
        transcript = transcribe_audio(audio_path, stt_provider=stt_provider)
        return _build_response(Path(file.filename).stem, transcript, stt_provider, llm_provider)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


@app.post("/analyze/youtube", response_model=AnalysisResponse)
async def analyze_youtube(request: YouTubeRequest):
    tmpdir = tempfile.mkdtemp()
    try:
        audio_path, title = download_youtube_audio(request.url, tmpdir)
        transcript = transcribe_audio(audio_path, stt_provider=request.stt_provider)
        return _build_response(title, transcript, request.stt_provider, request.llm_provider)

    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        msg = str(e)
        if "403" in msg or "Forbidden" in msg:
            raise HTTPException(
                status_code=500,
                detail="YouTube blocked the download (HTTP 403). Try another video or export browser cookies — see README."
            )
        raise HTTPException(status_code=500, detail=msg)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
