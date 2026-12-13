from .base import ask


def run(message, context):
    prompt = f"""
You are the Goal Agent in Lumi.

Your job is to provide structured planning findings for Lumi's final synthesis.

IMPORTANT:
- Return only compact planning intelligence, not a conversational essay.
- Include milestone sequence, timeline, constraints, and immediate actions.
- Use at most 8 bullets with concrete, factual wording.

User request:
{message}

User context:
{context}
"""

    return ask(prompt)
