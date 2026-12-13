from datetime import date, timedelta

from backend.session import uid
from fastapi import APIRouter, Query

from database.db import SessionLocal
from database.models import BloomTracker

router = APIRouter()


# ==========================
# GET TODAY RECORD
# ==========================

def get_today_record(db):

    today = str(date.today())

    record = db.query(BloomTracker).filter(BloomTracker.user_id == uid()).filter(
        BloomTracker.date == today
    ).first()

    if not record:

        record = BloomTracker(
            user_id=uid(),
            date=today,
            height=0,
            weight=0,
            goal_weight=0,
            bmi="0",
            steps=0,
            step_goal=10000,
            distance_km=0,
            fitness_goal="General Fitness",
        )

        db.add(record)
        db.commit()
        db.refresh(record)

    return record


# ==========================
# SAVE BMI
# ==========================

@router.post("/save-bmi")
def save_bmi(
    height: int = Query(..., ge=100, le=250),
    weight: int = Query(..., ge=20, le=300),
    goal_weight: int = Query(..., ge=20, le=300),
    fitness_goal: str = Query(..., min_length=1, max_length=50),
):
    with SessionLocal() as db:
        record = get_today_record(db)
        bmi = round(weight / ((height / 100) ** 2), 2)
        record.height = height
        record.weight = weight
        record.goal_weight = goal_weight
        record.bmi = str(bmi)
        record.fitness_goal = fitness_goal
        db.commit()
        return {"message": "BMI Saved", "bmi": bmi}


# ==========================
# GET BLOOM DATA
# ==========================

@router.get("/bloom-data")
def bloom_data():
    with SessionLocal() as db:
        record = get_today_record(db)
        return {
            "height": record.height,
            "weight": record.weight,
            "goal_weight": record.goal_weight,
            "fitness_goal": record.fitness_goal,
            "bmi": record.bmi,
            "steps": record.steps,
            "step_goal": record.step_goal,
            "distance_km": record.distance_km,
        }


# ==========================
# ADD STEPS
# ==========================

@router.post("/add-steps")
def add_steps(
    steps: int = Query(..., gt=0, le=100000)
):
    with SessionLocal() as db:
        record = get_today_record(db)
        record.steps += steps
        db.commit()
        return {"message": "Steps Added", "steps": record.steps}

# ==========================
# ADD DISTANCE
# ==========================

def add_walking_activity(distance_km: float) -> dict:
    """Store an estimated walking contribution; the estimate is not medical data."""
    estimated_steps = int(distance_km * 1300)
    with SessionLocal() as db:
        record = get_today_record(db)
        record.distance_km += distance_km
        record.steps += estimated_steps
        db.commit()
        return {
            "distance_km": record.distance_km,
            "estimated_steps_added": estimated_steps,
            "steps": record.steps,
        }


@router.post("/add-distance")
def add_distance(distance_km: float = Query(..., gt=0, le=100)):
    """Backward-compatible endpoint for the original frontend."""
    return add_walking_activity(distance_km)


@router.post("/add-walk")
def add_walk(km: float = Query(..., gt=0, le=100)):
    """Add walking distance using the name expected by the updated frontend."""
    return add_walking_activity(km)
# ==========================
# BLOOM SCORE
# ==========================

@router.get("/bloom-score")
def bloom_score():
    with SessionLocal() as db:
        record = get_today_record(db)
        step_score = min(int((record.steps / max(record.step_goal, 1)) * 80), 80)
        profile_score = 20 if record.height and record.weight and record.goal_weight else 0
        return {"score": min(step_score + profile_score, 100)}


# ==========================
# FITNESS LEVEL
# ==========================

@router.get("/fitness-level")
def fitness_level():
    with SessionLocal() as db:
        record = get_today_record(db)
        step_score = min(int((record.steps / max(record.step_goal, 1)) * 100), 100)
        if step_score < 20:
            level = "🌱 Beginner"
        elif step_score < 40:
            level = "🌿 Active"
        elif step_score < 60:
            level = "🌳 Fit"
        elif step_score < 80:
            level = "🌸 Athlete"
        else:
            level = "👑 Champion"
        return {"level": level}


# ==========================
# STREAK
# ==========================

@router.get("/bloom-streak")
def bloom_streak():
    with SessionLocal() as db:
        records = {record.date: record for record in db.query(BloomTracker).filter(BloomTracker.user_id == uid()).all()}
        streak = 0
        check_date = date.today()
        while True:
            record = records.get(str(check_date))
            if not record or record.steps <= 0:
                break
            streak += 1
            check_date -= timedelta(days=1)
        return {"streak": streak}


# ==========================
# ACHIEVEMENTS
# ==========================

@router.get("/bloom-achievements")
def bloom_achievements():
    with SessionLocal() as db:
        records = db.query(BloomTracker).filter(BloomTracker.user_id == uid()).all()
        active_days = sum(record.steps > 0 for record in records)
        lifetime_steps = sum(record.steps for record in records)
        achievements = []
        if active_days >= 1:
            achievements.append("🌱 First Step")
        if active_days >= 3:
            achievements.append("🔥 3 Day Streak")
        if active_days >= 7:
            achievements.append("🔥 7 Day Streak")
        if active_days >= 30:
            achievements.append("🏆 30 Day Streak")
        if lifetime_steps >= 10_000:
            achievements.append("👣 10K Steps")
        if lifetime_steps >= 100_000:
            achievements.append("👣 100K Lifetime Steps")
        return {"achievements": achievements}


@router.get("/bloom-history")
def bloom_history():
    with SessionLocal() as db:
        records = db.query(BloomTracker).filter(BloomTracker.user_id == uid()).order_by(BloomTracker.date.asc()).all()
        return [
            {
                "date": record.date,
                "height": record.height,
                "weight": record.weight,
                "goal_weight": record.goal_weight,
                "bmi": float(record.bmi) if record.bmi not in (None, "") else None,
                "steps": record.steps,
                "step_goal": record.step_goal,
                "distance_km": record.distance_km,
                "fitness_goal": record.fitness_goal,
            }
            for record in records
        ]
