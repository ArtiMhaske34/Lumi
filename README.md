# Lumi · Student workspace

**Arti Mhaske** · Python · Streamlit · FastAPI · LangGraph · Gemini · Chroma · SQLite

A student has an exam in three days, is 40% through revision and reports low energy. What should they do next? I built Lumi to connect deadlines, course material and daily routines in one workspace. The example below uses synthetic records from a running instance.

![Lumi recommends a 40-minute session and explains why](docs/moonlight.png)

[Portfolio case study](https://artimhaske34.github.io/arti_mhaske_portfolio/project.html?project=lumi) · [Offline evaluation](docs/evaluation.md) · [Architecture](docs/architecture.svg)

## Try it locally

From the repository root, use Python 3.12 and two PowerShell terminals. The dashboard, goals, habits, local file search and tests work without an API key.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python verify.py
.\.venv\Scripts\python evaluate.py
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

In terminal two, run the following command.

~~~powershell
.\.venv\Scripts\python -m streamlit run frontend/app.py --server.address 127.0.0.1
~~~

Open [Lumi](http://localhost:8501) and create a local account. Use a new database for this release. Old single-user records have no verified account ownership.

1. Add “Machine learning exam” in [North Star](docs/goals.png), set the deadline three days ahead and save progress at 40%.
2. In [Starlore](docs/starlore.png), upload a file named Machine learning.md with a paragraph about overfitting. Ask “What is overfitting?” to see the matching passage and location.
3. Log energy at 4/10 in Cloudhaven. Moonlight shortens each focus block to 15 minutes. Start the checklist or change progress yourself. Suggestions never edit stored goals.
4. Explore Dewdrop for water intake, Bloom for activity, [Lumi](docs/assistant.png) for chat and [Tomorrowland](docs/future.png) for longer-term planning.

## Design decisions

![How account-scoped requests flow through Lumi](docs/architecture.svg)

I used deterministic logic for daily planning so students can understand each recommendation. The earliest incomplete deadline wins. Ties favor lower progress, then high priority. File suggestions match title terms. At 75% progress the session switches to practice and error correction.

![Mixed topics select different specialist teams](docs/routing.svg)

The [router](backend/ai_engine/graph/lumi_graph.py) recognizes seven categories using word boundaries and phrases. Six specialist branches can run in parallel. The graph keeps successful findings if a branch fails, then synthesizes a response. Memory is optional. On a hand-written suite, primary routing improved from 29/50 to 50/50. [See the test design and limits](docs/evaluation.md).

![Local passages and optional vector search](docs/retrieval.svg)

Starlore accepts PDF, DOCX, PPTX, TXT and Markdown up to 5 MB. Local search quotes matching text with a page, slide or paragraph. With Gemini enabled, indexing builds a separate Chroma collection per account and publishes it after successful writes. The study agent tries the active index and falls back to lexical matches. The local passage display is separate from generative chat, which can produce unsupported claims.

## Data and model boundaries

For optional AI features, copy .env.example to .env, set GEMINI_API_KEY, restart FastAPI and enable Gemini in the sidebar. Indexing sends note text to Google. AI actions may send prompts, goals, file titles, relevant passages, explicit form inputs and opted-in memories. Provider charges may apply. Chat does not automatically include fitness or check-in records. Review or clear saved facts from the sidebar.

This is a localhost prototype. Tokens are opaque, expire after eight hours and reset on restart. Run one backend worker. Passwords use salted PBKDF2. Files, indexes and SQLite records remain on disk without application-level encryption. Rebuilds retain older collections. Use synthetic data. Internet deployment would require HTTPS, rate limits, a durable session store and data-retention controls. Wellness features are for self-reflection only.
