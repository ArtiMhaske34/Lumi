"""Build factual, user-specific context for Lumi specialist agents."""

from datetime import date

from database.db import SessionLocal
from database.models import BloomTracker, CloudhavenEntry, File, Goal, WaterTracker


def build_life_context(user_id: int) -> str:
    """Return compact context sourced from stored data, never invented values."""
    today = str(date.today())
    with SessionLocal() as db:
        goals = (
            db.query(Goal)
            .filter(Goal.user_id == user_id)
            .order_by(Goal.deadline.asc())
            .limit(5)
            .all()
        )
        files = db.query(File).filter(File.user_id == user_id).limit(8).all()

    sections = []
    if goals:
        sections.append(
            "Goals: "
            + "; ".join(
                f"{goal.title} ({goal.progress}% — {goal.status}, deadline {goal.deadline})"
                for goal in goals
            )
        )
    if files:
        sections.append("Knowledge vault: " + ", ".join(file.title or file.file_name for file in files))

    return "\n".join(sections) or "No saved module data is available for this user yet."
