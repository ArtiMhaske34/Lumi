from .base import ask

def run(message, context):
    return ask(
        "You are the Memory Agent. Extract at most one stable fact, preference, "
        "goal, or decision worth persisting. Return exactly NONE when there is no "
        f"useful long-term fact. Request: {message}\nContext: {context}"
    )
