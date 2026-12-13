"""Central LangChain Gemini configuration for the AI engine."""

import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

FAST_MODEL = os.getenv("GEMINI_FAST_MODEL", os.getenv("GEMINI_MODEL", "gemini-2.5-flash"))
COMPLEX_MODEL = os.getenv("GEMINI_COMPLEX_MODEL", FAST_MODEL)
API_KEY = os.getenv("GEMINI_API_KEY")


@lru_cache(maxsize=2)
def get_llm(complex_request: bool = False) -> ChatGoogleGenerativeAI:
    """Return one configured model instance for simple or synthesis requests."""
    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to the project's .env file.")

    return ChatGoogleGenerativeAI(
        model=COMPLEX_MODEL if complex_request else FAST_MODEL,
        google_api_key=API_KEY,
        temperature=0.3,
        timeout=120,
        max_retries=2,
        # Specialist findings are deliberately compact; Lumi synthesis is allowed
        # enough room for complete roadmaps and cross-module advice.
        max_output_tokens=4096 if complex_request else 750,
    )
