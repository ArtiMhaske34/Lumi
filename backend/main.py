from fastapi import FastAPI

from database.db import Base, apply_sqlite_migrations, engine

from backend.auth import router as auth_router
from backend.upload import router as upload_router
from backend.ai import router as ai_router
from backend.goals import router as goals_router
from backend.dewdrop import router as dewdrop_router
from backend.bloom import router as bloom_router
from backend.cloudhaven import router as cloudhaven_router
from backend.starlore import router as starlore_router
from backend.ai_engine.router import router as real_ai_router

Base.metadata.create_all(bind=engine)
apply_sqlite_migrations()

app = FastAPI(
    title="Lumi",
    version="2.0.0"
)

app.include_router(auth_router)
app.include_router(upload_router)
app.include_router(ai_router)
app.include_router(goals_router)
app.include_router(dewdrop_router)
app.include_router(bloom_router)
app.include_router(cloudhaven_router)
app.include_router(starlore_router)
app.include_router(real_ai_router)

@app.get("/")
def home():
    return {
        "message": "Lumi Backend Running Successfully"
    }


from fastapi import Request
from fastapi.responses import JSONResponse
from backend.session import identity, resolve
from backend.ai_engine.memory.store import DB_PATH, get_memories
import sqlite3
import logging
import os


@app.middleware("http")
async def authenticate(request: Request, call_next):
    path = request.url.path.rstrip("/")
    reset = None
    if path not in {"", "/signup", "/login", "/docs", "/openapi.json", "/redoc"}:
        token = request.headers.get("Authorization", "")
        account = resolve(token[7:], path == "/logout" and request.method == "POST") if token.startswith("Bearer ") else None
        if not account:
            return JSONResponse({"detail": "Sign in again to continue."}, 401)
        if path.startswith(("/ai/", "/generate-", "/starlore/reindex")):
            if request.headers.get("X-Allow-Gemini") != "yes":
                return JSONResponse({"detail": "Enable Gemini in the sidebar to use this feature."}, 403)
            if not os.getenv("GEMINI_API_KEY"):
                return JSONResponse({"detail": "Configure a Gemini key on the server first."}, 503)
        reset = identity.set(account)
    try:
        return await call_next(request)
    except Exception as exc:
        logging.error("Request failed (%s)", type(exc).__name__)
        return JSONResponse({"detail": "Unable to complete this request."}, 500)
    finally:
        if reset is not None:
            identity.reset(reset)


@app.post("/logout")
def logout():
    return {"signed_out": True}


@app.get("/memories")
def memories():
    return get_memories(identity.get(), limit=100)


@app.delete("/memories")
def forget():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM ai_memories WHERE user_id=?", (identity.get(),))
    return {"cleared": True}
