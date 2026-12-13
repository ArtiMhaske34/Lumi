from .base import ask

def run(message, context):
    return ask(
        "You are the Progress Agent. Use only supplied data; if data is missing, "
        "say so. Return concise findings: improvements, gaps, and up to 3 next actions. "
        f"Request: {message}\nAvailable context: {context}"
    )
