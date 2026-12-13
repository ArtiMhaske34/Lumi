"""Read-only daily planning. No model or persistence required."""
from datetime import date
import re


def plan(goals, files, energy=None, today=None):
    today = today or date.today()
    active = [g for g in goals if g["progress"] < 100 and g["status"] != "Completed"]
    if not active:
        return None
    def due(g):
        try:
            return (date.fromisoformat(g["deadline"]) - today).days
        except (TypeError, ValueError):
            return 9999
    active.sort(key=lambda g: (due(g), g["progress"], g["priority"] != "High"))
    goal = active[0]
    def words(text):
        return set(re.findall("[a-z0-9]{3,}", text.lower())) - {"the", "and", "for", "exam", "notes"}
    def score(file):
        return len(words(goal["title"]) & words(file["title"]))
    note = max(files, key=score, default=None)
    source = note["title"] if note and score(note) else None
    focus = 15 if energy is not None and energy <= 4 else 25
    review = goal["progress"] >= 75
    tasks = [(focus, ("Test yourself on " if review else "Review ") + (source or goal["title"])),
             (5, "Take a short break"),
             (10 if review else focus, "Correct missed questions" if review else "Practise without your notes"),
             (5, "Record progress in North Star")]
    return dict(goal=goal, days=due(goal), source=source, tasks=tasks, active=active,
                duration=sum(m for m, _ in tasks))
