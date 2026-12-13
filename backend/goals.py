from backend.session import uid
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel, Field
from datetime import date

from database.db import SessionLocal
from database.models import Goal

router = APIRouter()


# ==========================
# REQUEST MODEL
# ==========================

class GoalRequest(BaseModel):

    title: str = Field(min_length=1, max_length=160, pattern=r"\S")
    description: str
    category: str
    priority: str
    deadline: date


# ==========================
# ADD GOAL
# ==========================

@router.post("/add-goal")
def add_goal(data: GoalRequest):

    db = SessionLocal()

    new_goal = Goal(
        user_id=uid(),
        title=data.title,
        description=data.description,
        category=data.category,
        priority=data.priority,
        deadline=str(data.deadline),
        progress=0,
        status="In Progress"
    )

    db.add(new_goal)
    db.commit()

    return {
        "message": "Goal Added Successfully"
    }


# ==========================
# GET ALL GOALS
# ==========================

@router.get("/goals")
def get_goals():

    db = SessionLocal()

    goals = db.query(Goal).filter(Goal.user_id == uid()).all()

    result = []

    for goal in goals:

        result.append({
            "id": goal.id,
            "title": goal.title,
            "description": goal.description,
            "category": goal.category,
            "priority": goal.priority,
            "deadline": goal.deadline,
            "progress": goal.progress,
            "status": goal.status
        })

    return result


# ==========================
# UPDATE PROGRESS
# ==========================

@router.put("/update-progress/{goal_id}")
def update_progress(
    goal_id: int,
    progress: int = Query(ge=0, le=100)
):

    db = SessionLocal()

    goal = db.query(Goal).filter(Goal.user_id == uid()).filter(
        Goal.id == goal_id
    ).first()

    if not goal:

        raise HTTPException(404, "Goal not found")

    goal.progress = progress
    goal.status = "Completed" if progress == 100 else "In Progress"

    db.commit()

    return {
        "message": "Progress Updated"
    }


# ==========================
# COMPLETE GOAL
# ==========================

@router.put("/complete-goal/{goal_id}")
def complete_goal(goal_id: int):

    db = SessionLocal()

    goal = db.query(Goal).filter(Goal.user_id == uid()).filter(
        Goal.id == goal_id
    ).first()

    if not goal:

        raise HTTPException(404, "Goal not found")

    goal.progress = 100
    goal.status = "Completed"

    db.commit()

    return {
        "message": "Goal Completed"
    }


# ==========================
# DELETE GOAL
# ==========================

@router.delete("/delete-goal/{goal_id}")
def delete_goal(goal_id: int):

    db = SessionLocal()

    goal = db.query(Goal).filter(Goal.user_id == uid()).filter(
        Goal.id == goal_id
    ).first()

    if not goal:

        raise HTTPException(404, "Goal not found")

    db.delete(goal)

    db.commit()

    return {
        "message": "Goal Deleted"
    }