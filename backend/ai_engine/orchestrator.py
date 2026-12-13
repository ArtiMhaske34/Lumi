from .graph.lumi_graph import lumi_graph
from .memory.store import init_memory

init_memory()

def run_lumi(message: str, user_id: int, use_memory: bool = False):
    result = lumi_graph.invoke({"use_memory": use_memory, "message": message, "user_id": user_id, "agent_results": []})
    return {
        "response": result.get("final_response", "I couldn't generate a response."),
        "intent": result.get("intent", "general"),
        "intents": result["intents"],
        "unavailable": [r["agent"] for r in result["agent_results"] if r.get("failed")],
        "agents": [r["agent"] for r in result.get("agent_results", [])],
    }
