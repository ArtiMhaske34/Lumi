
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


import re

RULES = {
    "study": r"study|learn|notes?|pdf|quiz|flashcards?|explain|revise|revision|exam|teach|practice|understand",
    "goal": r"goals?|roadmap|milestones?|achieve|deadline|target|objective|schedule",
    "progress": r"progress|streak|performance|improving|improved|how far|on track|completed",
    "skill_gap": r"skills?|skill gap|weakness|weak spots|missing|better at|struggling|gaps?",
    "wellness": r"stress(?:ed)?|mood|sleep|wellness|tired|exercise|exhausted|energy|burnout|overwhelmed",
    "future": r"future|career|6 months|1 year|one.year|vision|internship|job|long.term",
}


def intents(message):
    return [name for name, pattern in RULES.items()
            if re.search(r"\b(?:" + pattern + r")\b", message.lower())] or ["general"]


def classify(state):
    user = state["user_id"]
    selected = intents(state["message"])
    memories = memory_context(user) if state.get("use_memory") else ""
    return {"intent": selected[0], "intents": selected, "memories": memories,
            "life_context": build_life_context(user)}


def fanout(state):
    mapping = {"goal": ["goal", "skill_gap"], "study": ["study", "skill_gap"],
               "progress": ["progress", "skill_gap"], "skill_gap": ["skill_gap", "study"],
               "wellness": ["wellness"], "future": ["future", "goal", "skill_gap"],
               "general": ["goal", "progress"]}
    selected = state["intents"]
    names = selected if len(selected) > 1 else mapping[selected[0]]
    return [Send(name, state) for name in names]


def make_agent(name, fn):
    def node(state):
        context = "\n\n".join(
            part for part in [state.get("life_context", ""), state.get("memories", "")]
            if part
        )

        # RAG is used by the Study Agent.
        if name == "study":
            try:
                hits = retrieve(state["message"], user_id=state["user_id"])

                if hits:
                    context += "\n\n" + "\n\n".join(
                        h["source"]["title"] + " " + h["source"]["location"] + " " + h["content"] for h in hits
                    )

            except Exception as exc:
                context += "\nRetrieval unavailable. Do not claim support from notes."

        try:
            result = fn.run(state["message"], context)
            if not result:
                raise ValueError
        except Exception:
            return {"agent_results": [{"agent": name, "result": "", "failed": True}]}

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
    if not any(r["result"] for r in state["agent_results"]):
        return {"final_response": "The specialists are unavailable. Please retry."}
    results = "\n\n".join(
        f"[{r['agent']}]\n{r['result']}"
        for r in state.get("agent_results", []) if r["result"]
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

    try:
        return {"final_response": ask(prompt, complex_request=True)}
    except Exception:
        return {"final_response": "Synthesis unavailable. Individual findings:\n" + results}


def save_memory(state):
    if not state.get("use_memory") or any(r.get("failed") for r in state["agent_results"]):
        return {}
    try:
        candidate = memory_agent.run(
            state["message"],
            state.get("final_response", "")
        )

        if candidate.strip().upper() != "NONE":
            remember(
                state["user_id"],
                candidate,
                state.get("intent", "general")
            )

    except Exception as exc:
        # Memory must not make an otherwise successful Lumi response disappear,
        # but failures are retained in server logs for diagnosis.
        import logging

        logging.getLogger(__name__).warning("Memory write failed (%s)", type(exc).__name__)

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
