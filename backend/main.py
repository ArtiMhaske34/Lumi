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
    version="1.0.0"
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
