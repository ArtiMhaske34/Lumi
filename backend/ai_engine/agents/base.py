from backend.ai_engine.llm import get_llm


def ask(prompt: str, *, complex_request: bool = False) -> str:
    """Run a Gemini request through the single AI-engine configuration."""
    result = get_llm(complex_request).invoke(prompt)
    return result.content if hasattr(result, "content") else str(result)
