"""Offline regression suite. Runs on disposable records and never calls Gemini."""
from pathlib import Path
import os
import tempfile
import statistics
import time
from unittest.mock import patch, Mock
from datetime import date

original = Path.cwd()
tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.chdir(tmp.name)
Path("database").mkdir()
os.environ["GEMINI_API_KEY"] = "offline-test"
from fastapi.testclient import TestClient
from backend.main import app
from backend.ai_engine.graph.lumi_graph import intents, fanout
from backend.ai_engine.rag import retriever as rag
from backend.ai_engine.memory import store
from backend.ai_engine.memory.manager import remember
from frontend.planner import plan


store.init_memory()
groups = {
 "study": "Explain PCA|quiz me|study for statistics|learn Java|prepare for the exam|review my notes|teach me Python|help me revise",
 "goal": "Set a goal|build a roadmap|set milestones|new deadline|weekly target|schedule my day|define an objective",
 "skill_gap": "Which skills do I lack|identify my weakness|what am I missing|better at SQL|find gaps|I am struggling|my weak spots",
 "progress": "check progress|show my streak|am I improving|how far along|review my performance|am I on track|what have I completed",
 "future": "plan my career|next internship|in 6 months|my vision|future plans|find a job|long term direction",
 "wellness": "I am tired|check my mood|sleep advice|feeling stressed|low energy|avoid burnout|I feel overwhelmed",
 "general": "hi there|thanks|hello|good morning|tell a joke|I like music|employment news",
}
examples = [(q, label) for label, line in groups.items() for q in line.split("|")]
scores = [(q, label, intents(q)[0]) for q, label in examples]
assert all(y == pred for _,y,pred in scores)
print("Primary route", sum(y == pred for _, y, pred in scores), "/", len(scores))
for q, label, pred in scores:
    if pred != label:
        print("Miss", q, label, pred)
mixed = [
    ("Study for my career", "study future"), ("exam stress", "study wellness"),
    ("goal progress", "goal progress"), ("skills for a job", "skill_gap future"),
    ("energy and progress", "progress wellness"), ("future goals", "goal future"),
    ("quiz my skills", "study skill_gap"), ("sleep schedule", "goal wellness"),
    ("internship deadline", "goal future"), ("track exam progress", "study progress"),
    ("skill gap and goals", "goal skill_gap"), ("career burnout", "wellness future"),
    ("study goals", "study goal"), ("tired and struggling", "skill_gap wellness"),
    ("learn skills for a job", "study skill_gap future"),
]
# Frozen original router for paired comparison on the same examples.
legacy = {
    "study": "study learn notes pdf quiz flashcard explain".split(),
    "goal": "goal roadmap milestone achieve".split(),
    "progress": "progress streak performance improving".split(),
    "skill_gap": ["skill gap","skills","weakness","missing skill"],
    "wellness": "stress mood sleep wellness tired exercise".split(),
    "future": ["future","career","6 months","1 year","vision"],
}
def baseline(q):
    return next((name for name, keys in legacy.items() if any(k in q.lower() for k in keys)), "general")

print("Legacy primary correct",sum(baseline(q)==label for q,label in examples))
print("Single-route label coverage",sum(baseline(q) in expected.split() for q,expected in mixed),
      "of",sum(len(expected.split()) for q,expected in mixed))
for q, expected in mixed:
    assert {x.node for x in fanout({"intents": intents(q)})} == set(expected.split()), q
print("Mixed specialist sets", len(mixed), "passed")

topics = """linear regression|logistic regression|random forest|gradient descent|decision tree|feature scaling|cross validation|learning rate|confusion matrix|neural network|vector search|cosine similarity|query planning|binary search|linked list|merge sort|cloud storage|load balancing|memory allocation|virtual memory|unit testing|integration testing|version control|data leakage|model evaluation|data normalization|standard deviation|confidence interval|probability distribution|hypothesis testing""".split("|")
rows = [dict(content=f"The {topic} seminar meets in room {i+20}.", source=i) for i,topic in enumerate(topics)]
unsupported = "astronomy|chemistry|microbiology|compilers|optics|geography|algebra|geometry|literature|civil engineering|genetics|economics|anatomy|music|astronautics".split("|")
times = []
for i, topic in enumerate(topics):
    start = time.perf_counter()
    hits = rag.rank(f"What room for {topic}?", rows)
    times.append(1000*(time.perf_counter()-start))
    assert i in [r["source"] for r in hits]
for topic in unsupported:
    assert not rag.rank(f"What room for {topic}?", rows)
print("Local recall@5", len(rows), "passed. Absent topics", len(unsupported), "passed.")
print("In-memory ranking ms median / p95", round(statistics.median(times),3), round(sorted(times)[28],3))

client = TestClient(app)
checks = 0
def request(method, url, headers=None, status=200, **kwargs):
    global checks
    res = client.request(method, url, headers=headers or {}, **kwargs)
    assert res.status_code == status, (url, res.status_code, res.text[:180])
    checks += 1
    return res.json()

def account(name):
    payload = dict(name=name,email=name+"@example.org",password="sample passphrase")
    request("POST","/signup",json=payload)
    token = request("POST","/login",json=payload)["token"]
    return {"Authorization":"Bearer "+token}

for path, methods in app.openapi()["paths"].items():
    if path not in ["/", "/signup", "/login"]:
        for method in methods:
            request(method,path,status=401)
a,b=account("A"),account("B")
request("POST","/ai/lumi",a,403,json={"message":"Hello"})
request("POST","/add-goal",a,json=dict(title="Regression",deadline="2027-01-12",description="",category="Study",priority="High",user_id=2))
goals = request("GET","/goals",a)
assert not request("GET","/goals?user_id=1",b)
gid = goals[0]["id"]
for verb, url in [("PUT",f"/update-progress/{gid}?progress=70"),("PUT",f"/complete-goal/{gid}"),("DELETE",f"/delete-goal/{gid}")]:
    request(verb,url,b,404)
for progress in [-1,101,0,100,40]:
    request("PUT",f"/update-progress/{gid}?progress={progress}",a,200 if 0<=progress<=100 else 422)
request("POST","/add-water?amount=200",a)
assert request("GET","/water-today",b)["water_intake"] == 0
request("POST","/add-steps?steps=500",a)
assert request("GET","/bloom-data",b)["steps"] == 0
request("POST","/cloudhaven/check-in",a,json=dict(mood="Good",energy=3,stress=6,user_id=2))
assert not request("GET","/cloudhaven/history?user_id=1",b)
for name, data, status in [("empty.txt",b"",422),("bad.pdf",b"test",422),("bad.exe",b"x",415),("big.md",b"x"*5300000,413),("Regression.md",b"Seminar\nRegression meets in room 42",200)]:
    request("POST","/upload-file",a,status,files={"file":(name,data)})
assert request("GET","/files",b) == []
for headers, count in [(a,1),(b,0)]:
    result=request("POST","/starlore/query",headers,json=dict(question="What room for regression?",user_id=1))
    assert len(result["sources"]) == count
    if count:
        assert result["sources"] == ["Regression.md · Paragraph 2"]
request("POST","/generate-file-summary/1",dict(b,**{"X-Allow-Gemini":"yes"}),404)
with patch.object(rag,"vector_store",return_value=Mock()):
    assert rag.build_index(1) == 2
    pointer = rag.PERSIST_DIR / "1/current"
    before = pointer.read_text()
    assert not rag.build_index(2) and before == pointer.read_text()
    with patch.object(rag,"vector_store",side_effect=RuntimeError):
        try:
            rag.build_index(1)
        except RuntimeError:
            assert pointer.read_text()==before
remember(1,"I prefer short sessions")
remember(1,"I prefer short sessions")
assert len(request("GET","/memories",a))==1
assert not request("GET","/memories",b)
request("DELETE","/memories",a)
assert not request("GET","/memories",a)
for energy in [None,1,4,5,10]:
    for progress in [0,80,100]:
        data=plan([dict(goals[0],progress=progress)], [dict(title="Regression.md")],energy,date(2027,1,10))
        if progress==100:
            assert not data
        else:
            assert data["days"]==2 and data["source"]=="Regression.md"
            assert data["tasks"][0][0]==(15 if energy and energy<=4 else 25)
            assert data["tasks"][2][0]==(10 if progress>=75 else data["tasks"][0][0])
request("POST","/logout",a)
request("GET","/goals",a,401)
print("15 planning cases passed.", checks, "HTTP status assertions passed.")


from database.db import engine
import gc
client.close()
gc.collect()
engine.dispose()
os.chdir(original)
tmp.cleanup()
