import os
from typing import Literal

LLMProvider = Literal["openai", "gemini"]

SUMMARY_PROMPT = """You are an expert content analyst. Given the transcript below, provide:

1. **Summary** (3-5 sentences): A concise overview of the main content.
2. **Key Topics** (bullet list): The 5 most important topics discussed.
3. **Key Insights** (bullet list): 3-5 actionable or notable insights from the content.
4. **Sentiment Analysis**: Overall sentiment (Positive / Neutral / Negative) with a brief explanation.
5. **Target Audience**: Who would benefit most from this content.
6. **Content Category**: (e.g. Education, Tutorial, News, Entertainment, Business, etc.)

Format your response clearly using the section headers above.

TRANSCRIPT:
{transcript}
"""


def analyze_with_openai(transcript: str) -> dict:
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an expert content analyst specializing in video content analysis."},
            {"role": "user", "content": SUMMARY_PROMPT.format(transcript=transcript)}
        ],
        temperature=0.3,
        max_tokens=1500,
    )
    return parse_analysis(response.choices[0].message.content)


def analyze_with_gemini(transcript: str) -> dict:
    import google.generativeai as genai
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(SUMMARY_PROMPT.format(transcript=transcript))
    return parse_analysis(response.text)


def parse_analysis(raw_text: str) -> dict:
    """Parse the LLM markdown response into structured sections."""
    sections = {
        "summary": "",
        "key_topics": [],
        "key_insights": [],
        "sentiment": "",
        "target_audience": "",
        "content_category": "",
        "raw": raw_text,
    }

    section_map = {
        "summary": "summary",
        "key topics": "key_topics",
        "key insights": "key_insights",
        "sentiment": "sentiment",
        "target audience": "target_audience",
        "content category": "content_category",
    }

    current_section = None
    buffer = []

    def flush(sec, buf):
        text = "\n".join(buf).strip()
        if sec in ("key_topics", "key_insights"):
            sections[sec] = [l.lstrip("•-*123456789. ").strip() for l in buf if l.strip()]
        else:
            sections[sec] = text

    for line in raw_text.split("\n"):
        clean = line.strip().lstrip("#").strip().lower()
        matched = next((v for k, v in section_map.items() if k in clean and ("**" in line or line.startswith("#"))), None)
        if matched:
            if current_section:
                flush(current_section, buffer)
            current_section = matched
            buffer = []
        elif current_section:
            buffer.append(line)

    if current_section:
        flush(current_section, buffer)

    return sections


def analyze_transcript(transcript: str, provider: LLMProvider = "openai") -> dict:
    if provider == "gemini":
        return analyze_with_gemini(transcript)
    return analyze_with_openai(transcript)
