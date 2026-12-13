from .base import ask

def run(message, context):
    return ask(
        "You are the Wellness Agent. Give concise supportive, non-diagnostic findings "
        "and small practical steps. Do not diagnose or prescribe treatment. "
        f"Request: {message}\nContext: {context}"
    )
