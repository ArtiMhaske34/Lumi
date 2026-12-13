"""Optional Gemini client."""
from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
TIMEOUT_MS = int(os.getenv("GEMINI_TIMEOUT_MS", "30000"))

from google import genai
from google.genai import types

_client = genai.Client(api_key=API_KEY, http_options=types.HttpOptions(timeout=TIMEOUT_MS)) if API_KEY else None


def generate_text(prompt: str, *, max_output_tokens: int = 900, temperature: float = 0.5) -> str:
    """Generate text with a bounded server-side timeout."""
    try:
        if not _client:
            raise RuntimeError("Gemini is not configured")
        response = _client.models.generate_content(
            model=MODEL_NAME, contents=prompt,
            config={"temperature": temperature, "max_output_tokens": max_output_tokens},
        )
        text = getattr(response, "text", None)
        if not text:
            raise RuntimeError("Gemini returned no text response.")
        return text.strip()
    except Exception as exc:
        raise RuntimeError(f"Gemini request failed: {exc}") from exc


def generate_summary(text: str) -> str:
    return generate_text(
        "Summarize the following content in 5 concise bullet points.\n\n"
        + text[:10000]
    )


def generate_subject(text: str) -> str:
    return generate_text(
        "Identify the primary subject. Return ONLY one category from this list: "
        "Machine Learning, Generative AI, Deep Learning, Data Science, Python, "
        "Cloud Computing, Software Engineering, Database Systems, Networking, "
        "Cyber Security, Other.\n\nContent:\n" + text[:5000],
        max_output_tokens=80,
        temperature=0.2,
    )


def generate_tags(text: str) -> str:
    return generate_text(
        "Generate 5 relevant tags. Return comma separated values only.\n\n"
        + text[:5000],
        max_output_tokens=80,
        temperature=0.3,
    )
