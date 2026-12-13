from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from database.db import SessionLocal
from database.models import CloudhavenEntry

router = APIRouter()


MOOD_SCORE = {
    "😔 Low": 20,
    "😐 Okay": 45,
    "🙂 Good": 65,
    "😊 Great": 82,
    "🌟 Excellent": 95,
}


class CheckInRequest(BaseModel):
    user_id: int = Field(default=1, ge=1)
    mood: str
    stress: int = Field(ge=1, le=10)
    energy: int = Field(ge=1, le=10)
    reflection: str = ""


def calculate_score(mood: str, stress: int, energy: int) -> int:
    mood_score = MOOD_SCORE.get(mood, 60)
    stress_score = (10 - stress) * 5
    energy_score = energy * 5
    return max(0, min(100, round(mood_score * 0.5 + stress_score * 0.25 + energy_score * 0.25)))


@router.post("/cloudhaven/check-in")
def check_in(data: CheckInRequest):
    today = str(date.today())
    score = calculate_score(data.mood, data.stress, data.energy)
    with SessionLocal() as db:
        record = db.query(CloudhavenEntry).filter(
            CloudhavenEntry.user_id == data.user_id,
            CloudhavenEntry.date == today,
        ).first()
        if not record:
            record = CloudhavenEntry(user_id=data.user_id, date=today)
            db.add(record)
        record.mood = data.mood
        record.stress = data.stress
        record.energy = data.energy
        record.reflection = data.reflection
        record.wellness_score = score
        db.commit()
        return {"message": "Check-in saved", "wellness_score": score}


@router.get("/cloudhaven/today")
def today(user_id: int = Query(default=1, ge=1)):
    with SessionLocal() as db:
        record = db.query(CloudhavenEntry).filter(
            CloudhavenEntry.user_id == user_id,
            CloudhavenEntry.date == str(date.today()),
        ).first()
        if not record:
            return {}
        return {
            "date": record.date,
            "mood": record.mood,
            "stress": record.stress,
            "energy": record.energy,
            "reflection": record.reflection,
            "wellness_score": record.wellness_score,
        }


@router.get("/cloudhaven/history")
def history(user_id: int = Query(default=1, ge=1)):
    with SessionLocal() as db:
        records = db.query(CloudhavenEntry).filter(
            CloudhavenEntry.user_id == user_id
        ).order_by(CloudhavenEntry.date.asc()).all()
        return [
            {
                "date": r.date,
                "stress": r.stress,
                "energy": r.energy,
                "wellness_score": r.wellness_score,
            }
            for r in records
        ]


@router.get("/cloudhaven/streak")
def streak(user_id: int = Query(default=1, ge=1)):
    with SessionLocal() as db:
        records = {
            r.date: r for r in db.query(CloudhavenEntry).filter(CloudhavenEntry.user_id == user_id).all()
        }
        count = 0
        current = date.today()
        while str(current) in records:
            count += 1
            current -= timedelta(days=1)
        return {"streak": count}


@router.get("/cloudhaven/achievements")
def achievements(user_id: int = Query(default=1, ge=1)):
    with SessionLocal() as db:
        records = db.query(CloudhavenEntry).filter(CloudhavenEntry.user_id == user_id).all()
        count = len(records)
        achievements = []
        if count >= 1:
            achievements.append("☁️ First Check-in")
        if count >= 3:
            achievements.append("🌤️ Three Reflections")
        if count >= 7:
            achievements.append("🌈 One Week of Check-ins")
        if count >= 30:
            achievements.append("🌌 Cloudhaven Regular")
        return {"achievements": achievements, "count": count}
