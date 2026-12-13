from backend.session import uid
from fastapi import Query, APIRouter
from datetime import date

from database.db import SessionLocal
from database.models import WaterTracker

router = APIRouter()


# ==========================
# GET TODAY RECORD
# ==========================

def get_today_record(db):

    today = str(date.today())

    record = db.query(WaterTracker).filter(WaterTracker.user_id == uid()).filter(
        WaterTracker.date == today
    ).first()

    if not record:

        record = WaterTracker(
            user_id=uid(),
            date=today,
            water_intake=0,
            daily_goal=3000
        )

        db.add(record)
        db.commit()
        db.refresh(record)

    return record


# ==========================
# ADD WATER
# ==========================

@router.post("/add-water")
def add_water(amount: int = Query(gt=0, le=10000)):

    db = SessionLocal()

    record = get_today_record(db)

    record.water_intake += amount

    db.commit()

    return {
        "message": "Water Added",
        "water_intake": record.water_intake
    }


# ==========================
# GET TODAY
# ==========================

@router.get("/water-today")
def water_today():

    db = SessionLocal()

    record = get_today_record(db)

    return {
        "water_intake": record.water_intake,
        "daily_goal": record.daily_goal
    }


# ==========================
# UPDATE GOAL
# ==========================

@router.put("/update-water-goal")
def update_goal(goal: int = Query(gt=0, le=20000)):

    db = SessionLocal()

    record = get_today_record(db)

    record.daily_goal = goal

    db.commit()

    return {
        "message": "Goal Updated"
    }


# ==========================
# RESET TODAY
# ==========================

@router.post("/reset-water")
def reset_water():

    db = SessionLocal()

    record = get_today_record(db)

    record.water_intake = 0

    db.commit()

    return {
        "message": "Water Reset"
    }


# ==========================
# HISTORY
# ==========================

@router.get("/water-history")
def water_history():

    db = SessionLocal()

    records = db.query(WaterTracker).filter(WaterTracker.user_id == uid()).all()

    result = []

    for record in records:

        result.append({
            "date": record.date,
            "water_intake": record.water_intake,
            "daily_goal": record.daily_goal
        })

    return result

# ==========================
# FOREST
# ==========================

@router.get("/forest")
def get_forest():

    db = SessionLocal()

    records = db.query(WaterTracker).filter(WaterTracker.user_id == uid()).order_by(
        WaterTracker.date.desc()
    ).all()

    forest = []

    for record in records:

        if record.water_intake >= record.daily_goal:

            tree = "🌳🍎"

        else:

            tree = "🌳"

        forest.append({
            "date": record.date,
            "tree": tree
        })

    return forest


# ==========================
# STREAK
# ==========================

@router.get("/streak")
def get_streak():

    db = SessionLocal()

    records = db.query(WaterTracker).filter(WaterTracker.user_id == uid()).order_by(
        WaterTracker.date.desc()
    ).all()

    streak = 0

    for record in records:

        if record.water_intake >= record.daily_goal:

            streak += 1

        else:

            break

    return {
        "streak": streak
    }


# ==========================
# ACHIEVEMENTS
# ==========================

@router.get("/achievements")
def get_achievements():

    db = SessionLocal()

    records = db.query(WaterTracker).filter(WaterTracker.user_id == uid()).all()

    fruit_trees = 0

    for record in records:

        if record.water_intake >= record.daily_goal:

            fruit_trees += 1

    achievements = []

    if fruit_trees >= 1:

        achievements.append(
            "🏅 First Bloom"
        )

    if fruit_trees >= 7:

        achievements.append(
            "🏅 One Week Hydrated"
        )

    if fruit_trees >= 30:

        achievements.append(
            "🏅 Forest Keeper"
        )

    if fruit_trees >= 100:

        achievements.append(
            "🏅 Tree Guardian"
        )

    return {
        "fruit_trees": fruit_trees,
        "achievements": achievements
    }