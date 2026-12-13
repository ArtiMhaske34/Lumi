import os
import sqlite3
from datetime import datetime

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DB_PATH = os.path.join(BASE_DIR, "database", "app.db")


def init_memory():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                memory TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


def add_memory(user_id: int, memory: str, category: str = "general"):
    init_memory()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO ai_memories(user_id,memory,category,created_at) VALUES(?,?,?,?)",
            (user_id, memory.strip(), category, datetime.utcnow().isoformat()),
        )
        conn.commit()


def get_memories(user_id: int, limit: int = 8):
    init_memory()
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT memory, category, created_at FROM ai_memories WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [{"memory": r[0], "category": r[1], "created_at": r[2]} for r in rows]
