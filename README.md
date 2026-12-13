# Lumi

**Arti Mhaske · Personal learning and goal planning · Local prototype**

A learner can save lecture notes, set a goal and ask what to study next. I built Lumi to bring those steps into one workspace so a question can draw on existing goals and study material.

**8 screens · 45 FastAPI paths · 6 specialist agents · 7 routing categories · 5 file formats**

![Moonlight dashboard with two sample learning goals](docs/moonlight.png)

## What I built

I connected a Streamlit interface to FastAPI and SQLite, implemented a LangGraph workflow that selects specialists for each message, and added document retrieval for study questions. The app keeps structured records separate from semantic search so a goal can be read directly without an embedding request.

| Screen | Task |
| --- | --- |
| Moonlight | Review active goals, notes and daily activity |
| [Starlore](docs/starlore.png) | Upload and review learning material |
| [North Star](docs/goals.png) | Track goals, priorities and deadlines |
| Dewdrop | Record water intake |
| Bloom | Review fitness inputs |
| Cloudhaven | Reflect on mood |
| [Lumi](docs/assistant.png) | Ask a question with saved context |
| [Tomorrowland](docs/future.png) | Explore a future plan and follow-up questions |

## System design

![Three paths through Streamlit, FastAPI, LangGraph, Gemini and SQLite](docs/architecture.svg)

FastAPI validates requests independently of the UI. SQLite keeps setup small for a local demo. The graph uses explicit branches so routing decisions can be inspected without asking a model to choose its own tools. A separate memory step can skip storage or fail without discarding a completed answer.

![Examples of study, future and wellness routing](docs/routing.svg)

The [router](backend/ai_engine/graph/lumi_graph.py) checks keywords in order. Study, goal, progress, skill gap, wellness and future each have a specialist. General requests use goal and progress. For example, “Study my career options” selects study before future. “I want to get better at Python” falls through to general. These predictable edge cases also show why a larger labeled intent set would be useful.

## Document retrieval

![Starlore ingestion, indexing and similarity search](docs/retrieval.svg)

The [retriever](backend/ai_engine/rag/retriever.py) keeps source metadata in Chroma. The study branch passes the text of matching chunks to the specialist. Answers can still be generated when search fails, and the UI does not guarantee passage-level citations. Check important claims against the original document.

## Run locally

Use Python 3.12. Run these commands from the project root in PowerShell.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python verify.py
Copy-Item .env.example .env
~~~

Set GEMINI_API_KEY in the new .env file. Start the API in one terminal.

~~~powershell
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

Start the UI in another terminal from the same folder.

~~~powershell
.\.venv\Scripts\python -m streamlit run frontend/app.py --server.address 127.0.0.1
~~~

Open [Lumi](http://localhost:8501) or [interactive API docs](http://127.0.0.1:8000/docs). Use synthetic data. Gemini receives prompts and may receive document text, goals and saved context. Live requests can incur provider charges.

## Verification and limits

[verify.py](verify.py) checks the API inventory, password hashing and ten graph cases spanning all seven categories. **10/10 offline workflows completed** with model, memory and retrieval dependencies replaced by test doubles. This measures control flow only. Screenshots show a local run with sample records.

For a live retrieval check, upload a synthetic TXT file containing “The seminar code is ALDER-482.” Run POST /ai/rag/reindex from the API docs. Ask “Explain what seminar code appears in my notes.” Inspect retrieved chunks and compare the answer with the file. Repeat with a question the file cannot answer. Live retrieval quality, latency and cost remain unmeasured.

Several endpoints assume user 1. Signup hashes passwords, but the API lacks per-request access controls. Keep it on localhost. Use a fresh database, since older plaintext credentials are unsupported. Wellness features are intended for personal reflection. Future work includes authenticated data isolation, source citations, and measuring retrieval recall against labeled questions.
