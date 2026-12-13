from .base import ask

def run(message, context):
    return ask(
        "You are the Study Agent. Return concise, evidence-grounded findings for Lumi. "
        "Use retrieved study material when present and explicitly state when it does "
        f"not contain the answer. User request: {message}\nRetrieved material:\n{context}"
    )
