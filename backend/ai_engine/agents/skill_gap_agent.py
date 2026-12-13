from .base import ask

def run(message, context):
    return ask(
        "You are the Skill Gap Agent. Infer the target skills from the user's actual "
        "request and stored context. Return ranked gaps and practical ways to close them, "
        f"in no more than 6 bullets. Request: {message}\nContext: {context}"
    )
