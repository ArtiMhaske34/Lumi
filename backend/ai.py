from __future__ import annotations

from backend.session import uid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.file_utils import extract_text
from backend.gemini_service import generate_summary, generate_text
from database.db import SessionLocal
from database.models import File as FileModel

router = APIRouter()


class SummaryRequest(BaseModel):
    text: str


class FitnessCoachRequest(BaseModel):
    goal: str
    context: str = ""
    fitness_goal: str = "General Fitness"
    steps: int = 0
    step_goal: int = 10000
    weight: float | None = None
    goal_weight: float | None = None
    bmi: float | None = None


class GoalPlannerRequest(BaseModel):
    goal: str
    timeline: str


class StudyActionRequest(BaseModel):
    file_id: int
    action: str


class LumiRequest(BaseModel):
    message: str
    history: list = Field(default_factory=list)


class FuturePlanRequest(BaseModel):
    timeframe: str
    vision: str


class CloudhavenAIRequest(BaseModel):
    mood: str
    stress: int = Field(ge=1, le=10)
    energy: int = Field(ge=1, le=10)
    reflection: str = ""


def _generate(prompt: str) -> str:
    try:
        return generate_text(prompt)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Service unavailable. Please retry later.") from exc


@router.post("/generate-summary")
def summary(data: SummaryRequest):
    return {"summary": _generate(
        "Summarize this content in 5 concise bullet points:\n\n" + data.text[:10000]
    )}


@router.post("/generate-file-summary/{file_id}")
def generate_file_summary(file_id: int):
    with SessionLocal() as db:
        file = db.query(FileModel).filter(FileModel.user_id == uid()).filter(FileModel.id == file_id).first()
        if not file:
            raise HTTPException(status_code=404, detail="File not found")
        text = extract_text(file.file_path)
        summary_text = _generate(
            "Summarize this document in 5 concise bullet points:\n\n" + text[:10000]
        )
        file.summary = summary_text
        db.commit()
        return {"summary": summary_text}


@router.post("/ai/fitness-coach")
def fitness_coach(data: FitnessCoachRequest):
    prompt = f"""You are the AI Fitness Coach inside a student wellness app.
Give safe, beginner-friendly general wellness guidance. Do not diagnose medical conditions,
prescribe treatment, or recommend dangerous dieting. If the user mentions a medical issue,
encourage professional guidance.

Goal: {data.goal}
Fitness goal: {data.fitness_goal}
Current steps: {data.steps}/{data.step_goal}
Weight: {data.weight}
Goal weight: {data.goal_weight}
BMI: {data.bmi}
Additional context: {data.context or 'None'}

Return:
1. A practical plan for today
2. 3-5 exercises or activity ideas
3. A realistic progression suggestion
4. One recovery/habit tip
"""
    return {"response": _generate(prompt)}


@router.post("/ai/goal-planner")
def goal_planner(data: GoalPlannerRequest):
    prompt = f"""You are a goal-planning agent for Lumi.
Turn this goal into an actionable roadmap.
Goal: {data.goal}
Timeline: {data.timeline}

Return:
- Goal interpretation
- 4-6 milestones
- skills to learn
- weekly actions
- measurable checkpoints
- likely risks and how to handle them
Keep it realistic for a student.
"""
    return {"response": _generate(prompt,)}


@router.post("/ai/study-action")
def study_action(data: StudyActionRequest):
    with SessionLocal() as db:
        file = db.query(FileModel).filter(FileModel.user_id == uid()).filter(FileModel.id == data.file_id).first()
        if not file:
            raise HTTPException(status_code=404, detail="File not found")
        text = extract_text(file.file_path)

    prompts = {
        "Explain simply": "Explain this material simply, with examples and key ideas.",
        "Create flashcards": "Create 10 useful question-answer flashcards from this material.",
        "Create quiz": "Create a 10-question quiz with answers and short explanations.",
        "Interview questions": "Create 10 interview questions from this material with concise model answers.",
        "Study plan": "Create a 7-day study plan using this material, ordered from fundamentals to practice.",
    }
    instruction = prompts.get(data.action, "Help the student learn this material.")
    return {"response": _generate(instruction + "\n\nMaterial:\n" + text[:12000])}


@router.post("/ai/chat")
def lumi(data: LumiRequest):
    history_text = "\n".join(
        f"{item[0]}: {item[1]}" for item in data.history[-10:] if isinstance(item, (list, tuple)) and len(item) == 2
    )
    prompt = f"""You are Lumi, a friendly personal learning assistant.
Be practical, encouraging, concise, and honest. Help with studying, goals, productivity,
wellness, and planning. Do not claim to have completed actions you did not complete.

Recent conversation:
{history_text or 'None'}

User:
{data.message}
"""
    return {"response": _generate(prompt)}


@router.post("/ai/future-plan")
def future_plan(data: FuturePlanRequest):
    prompt = f"""You are Tomorrowland, a future-self planning agent.
Future vision: {data.vision}
Time horizon: {data.timeframe}

Create:
1. future-self description
2. 3-5 outcomes
3. milestones
4. habits and weekly actions
5. one way to measure progress
Connect the plan to learning, career, health, and personal growth only when relevant.
"""
    return {"response": _generate(prompt)}


@router.post("/ai/cloudhaven")
def cloudhaven_ai(data: CloudhavenAIRequest):
    prompt = f"""You are Cloudhaven, a gentle wellness reflection assistant.
This is general wellness support, not mental-health diagnosis or treatment.
Mood: {data.mood}
Stress: {data.stress}/10
Energy: {data.energy}/10
Reflection: {data.reflection or 'No reflection provided'}

Give a short supportive reflection with:
- what the check-in suggests at a high level
- one small action for the next hour
- one simple self-care idea
- one reflection question
Avoid diagnosing, alarming language, or medical claims.
"""
    return {"response": _generate(prompt)}

