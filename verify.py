"""Run with python verify.py. No API calls or personal records required."""
import os
from unittest.mock import patch, Mock

os.environ["GEMINI_API_KEY"] = "offline-test"
from backend.main import app
from backend.auth import password_digest, matches
from backend.ai_engine.graph import lumi_graph as graph

CASES = [
    ("Explain recursion", "study", "study skill_gap"),
    ("Set a goal", "goal", "goal skill_gap"),
    ("Show my progress", "progress", "progress skill_gap"),
    ("What skills am I missing?", "skill_gap", "skill_gap study"),
    ("I feel tired", "wellness", "wellness"),
    ("Plan my career", "future", "future goal skill_gap"),
    ("Hello", "general", "goal progress"),
    ("Study my career options", "study", "study future"),
    ("I want to get better at Python", "skill_gap", "skill_gap study"),
    ("Plan a one-year roadmap", "goal", "goal future"),
]


def verify():
    paths = app.openapi()["paths"]
    assert len(paths) == 47 and "/ai/lumi" in paths and "/ai/chat" in paths
    digest = password_digest("sample")
    assert matches("sample", digest) and not matches("other", digest)
    assert digest != password_digest("sample")
    agents = {name + "_agent": Mock() for name in
              "study goal progress wellness skill_gap future memory".split()}
    for agent in agents.values():
        agent.run.return_value = "NONE"
    search = Mock(return_value=[{"content": "test passage", "source": {"title":"Test", "location":"Page 1"}}])
    with patch.multiple(graph, **agents, retrieve=search,
                        memory_context=lambda uid: "", build_life_context=lambda uid: "",
                        ask=Mock(return_value="merged"), remember=Mock()):
        workflow = graph.build_graph()
        for message, intent, names in CASES:
            search.reset_mock()
            result = workflow.invoke(dict(message=message, user_id=1, agent_results=[]))
            assert result["intent"] == intent, message
            assert sorted(a["agent"] for a in result["agent_results"]) == sorted(names.split())
            assert search.called == ("study" in names.split())
            assert result["final_response"] == "merged"
            print(intent, message, "OK")
    print("10/10 workflow checks passed. Model and retrieval calls were simulated.")


if __name__ == "__main__":
    verify()
