
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from backend.ai_engine.graph.state import LumiState
from backend.ai_engine.memory.manager import memory_context, remember
from backend.ai_engine.context import build_life_context
from backend.ai_engine.agents import (
    goal_agent,
    study_agent,
    progress_agent,
    skill_gap_agent,
    wellness_agent,
    future_agent,
    memory_agent,
)
from backend.ai_engine.agents.base import ask
from backend.ai_engine.rag.retriever import retrieve


def classify(state):
    text = state["message"].lower()

    intent = "general"

    if any(x in text for x in [
        "study", "learn", "notes", "pdf", "quiz",
        "flashcard", "explain"
    ]):
        intent = "study"

    elif any(x in text for x in [
        "goal", "roadmap", "milestone", "achieve"
    ]):
        intent = "goal"

    elif any(x in text for x in [
        "progress", "streak", "performance", "improving"
    ]):
        intent = "progress"

    elif any(x in text for x in [
        "skill gap", "skills", "weakness", "missing skill"
    ]):
        intent = "skill_gap"

    elif any(x in text for x in [
        "stress", "mood", "sleep", "wellness",
        "tired", "exercise"
    ]):
        intent = "wellness"

    elif any(x in text for x in [
        "future", "career", "6 months", "1 year", "vision"
    ]):
        intent = "future"

    return {
        "intent": intent,
        "memories": memory_context(state.get("user_id", 1)),
        "life_context": build_life_context(state.get("user_id", 1)),
    }


def fanout(state):
    mapping = {
        "goal": ["goal", "skill_gap"],
        "study": ["study", "skill_gap"],
        "progress": ["progress", "skill_gap"],
        "skill_gap": ["skill_gap", "study"],
        "wellness": ["wellness"],
        "future": ["future", "goal", "skill_gap"],
        "general": ["goal", "progress"],
    }

    return [
        Send(name, state)
        for name in mapping.get(
            state.get("intent", "general"),
            ["goal"]
        )
    ]


def make_agent(name, fn):
    def node(state):
        context = "\n\n".join(
            part for part in [state.get("life_context", ""), state.get("memories", "")]
            if part
        )

        # RAG is used by the Study Agent.
        if name == "study":
            try:
                hits = retrieve(state["message"], user_id=state.get("user_id", 1))

                if hits:
                    context += "\n\n" + "\n\n".join(
                        h["content"] for h in hits
                    )

            except Exception as exc:
                context += f"\nRAG unavailable: {exc}"

        result = fn.run(
            state["message"],
            context
        )

        return {
            "agent_results": [
                {
                    "agent": name,
                    "result": result,
                }
            ]
        }

    return node


def synthesize(state):
    results = "\n\n".join(
        f"[{r['agent']}]\n{r['result']}"
        for r in state.get("agent_results", [])
    )

    prompt = f"""
You are Lumi, a personal learning assistant.

Your job is to combine the specialist analyses into ONE complete,
high-quality answer for the user.

IMPORTANT RULES:

1. Answer the user's request completely in ONE response.
2. Do not stop halfway through.
3. Do not tell the user to ask for more.
4. Preserve useful details from the specialist agents.
5. Do not unnecessarily shorten a roadmap, plan, explanation,
   or set of recommendations.
6. Use clear headings and bullet points when useful.
7. Be practical and actionable.
8. Use the user's long-term memory when it is relevant.
9. Do not mention internal agents, routing, prompts, or LangGraph
   unless the user explicitly asks about the architecture.
10. If the specialist agents provide a roadmap, return the FULL roadmap.
11. End with a clear next action when appropriate.

USER:
{state["message"]}

LONG-TERM MEMORY:
{state.get("memories", "")}

SPECIALIST ANALYSES:
{results}
"""

    return {"final_response": ask(prompt, complex_request=True)}


def save_memory(state):
    try:
        candidate = memory_agent.run(
            state["message"],
            state.get("final_response", "")
        )

        if candidate.strip().upper() != "NONE":
            remember(
                state.get("user_id", 1),
                candidate,
                state.get("intent", "general")
            )

    except Exception as exc:
        # Memory must not make an otherwise successful Lumi response disappear,
        # but failures are retained in server logs for diagnosis.
        import logging

        logging.getLogger(__name__).exception("Unable to save long-term memory: %s", exc)

    return {}


def build_graph():

    g = StateGraph(LumiState)

    # -------------------------
    # Core nodes
    # -------------------------

    g.add_node("classify", classify)

    # -------------------------
    # Specialist agents
    # -------------------------

    agents = [
        ("goal", goal_agent),
        ("study", study_agent),
        ("progress", progress_agent),
        ("skill_gap", skill_gap_agent),
        ("wellness", wellness_agent),
        ("future", future_agent),
    ]

    for name, fn in agents:
        g.add_node(
            name,
            make_agent(name, fn)
        )

    # -------------------------
    # A reducer on ``agent_results`` accumulates updates from parallel branches.
    # ``defer=True`` supplies the fan-in barrier: synthesis runs after all
    # selected specialist branches complete, not once per specialist result.
    # -------------------------

    g.add_node(
        "synthesize",
        synthesize,
        defer=True,
    )

    g.add_node(
        "save_memory",
        save_memory,
    )

    # -------------------------
    # Graph flow
    # -------------------------

    g.add_edge(
        START,
        "classify"
    )

    g.add_conditional_edges(
        "classify",
        fanout,
    )

    # Every specialist reports to the deferred synthesis node.
    for name, _ in agents:
        g.add_edge(
            name,
            "synthesize"
        )

    g.add_edge(
        "synthesize",
        "save_memory"
    )

    g.add_edge(
        "save_memory",
        END
    )

    return g.compile()


lumi_graph = build_graph()
