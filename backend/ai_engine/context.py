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
        water = (
            db.query(WaterTracker)
            .filter(WaterTracker.user_id == user_id, WaterTracker.date == today)
            .first()
        )
        bloom = (
            db.query(BloomTracker)
            .filter(BloomTracker.user_id == user_id, BloomTracker.date == today)
            .first()
        )
        wellbeing = (
            db.query(CloudhavenEntry)
            .filter(CloudhavenEntry.user_id == user_id, CloudhavenEntry.date == today)
            .first()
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
    if water:
        sections.append(f"Hydration today: {water.water_intake} ml of {water.daily_goal} ml.")
    if bloom:
        sections.append(
            f"Fitness today: {bloom.steps} of {bloom.step_goal} steps; "
            f"distance {bloom.distance_km or 0} km; goal {bloom.fitness_goal or 'not set'}."
        )
    if wellbeing:
        sections.append(
            f"Wellbeing check-in today: mood {wellbeing.mood}; stress {wellbeing.stress}/10; "
            f"energy {wellbeing.energy}/10."
        )
    if files:
        sections.append("Knowledge vault: " + ", ".join(file.title or file.file_name for file in files))

    return "\n".join(sections) or "No saved module data is available for this user yet."
