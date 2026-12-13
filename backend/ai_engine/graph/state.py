import operator
from typing import Annotated, TypedDict

class LumiState(TypedDict, total=False):
    user_id: int
    message: str
    intent: str
    memories: str
    life_context: str
    rag_context: str
    agent_results: Annotated[list, operator.add]
    final_response: str

    intents: list[str]
    use_memory: bool
