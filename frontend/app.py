"""Lumi Streamlit frontend.

Run FastAPI first (default: http://127.0.0.1:8000), then start with:
    streamlit run app.py
"""

from __future__ import annotations

import os
from typing import Any

import requests
import streamlit as st
import pandas as pd


# ``app.py`` lives in ``frontend/`` while shared assets live at the project root.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "dewdrop")
API_BASE_URL = os.getenv("LUMI_API_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT_SECONDS = 10
AI_REQUEST_TIMEOUT_SECONDS = int(os.getenv("LUMI_AI_TIMEOUT_SECONDS", "120"))

# Do not pass width or resize GIFs: Streamlit preserves their existing animation.
SEED_GIF = os.path.join(ASSETS_DIR, "seed.gif")
PLANT_GIF = os.path.join(ASSETS_DIR, "plant.gif")
TREE_GIF = os.path.join(ASSETS_DIR, "tree.gif")
FLOWER_TREE_GIF = os.path.join(ASSETS_DIR, "flower_tree.gif")
FRUIT_TREE_GIF = os.path.join(ASSETS_DIR, "fruit_tree.gif")


st.set_page_config(page_title="Lumi", page_icon="🌙", layout="wide")


def api_request(method: str, path: str, **kwargs: Any) -> Any | None:
    """Call FastAPI safely so an offline backend never crashes Streamlit."""
    try:
        response = requests.request(
            method,
            f"{API_BASE_URL}{path}",
            timeout=AI_REQUEST_TIMEOUT_SECONDS if path.startswith("/ai/") else REQUEST_TIMEOUT_SECONDS,
            **kwargs,
        )
    except requests.RequestException as error:
        st.error("Backend connection error. Start FastAPI and try again.")
        st.caption(f"Details: {error}")
        return None

    if not response.ok:
        try:
            detail = response.json().get("detail") or response.json().get("error")
        except ValueError:
            detail = response.text or "No additional details returned."
        st.error(f"Request failed ({response.status_code}): {detail}")
        return None

    try:
        return response.json()
    except ValueError:
        return {}


def rerun_after_success(message: str) -> None:
    st.success(message)
    st.rerun()


def render_image(path: str, fallback: str) -> None:
    if os.path.exists(path):
        st.image(path)
    else:
        st.info(fallback)


def render_moonlight() -> None:
    st.title("🌙 Lumi")
    st.markdown("### Your Personal Growth Companion\n\nLearn 📚 | Grow 🌸 | Focus 🎯 | Thrive ✨")
    st.divider()
    st.success("✨ **Lumi**\n\nWelcome back to Moonlight. What would you like to improve today?")
    st.subheader("🌟 Life Overview")

    files = api_request("GET", "/files") or []
    goals = api_request("GET", "/goals") or []
    water = api_request("GET", "/water-today") or {}
    bloom = api_request("GET", "/bloom-data") or {}
    active_goals = [goal for goal in goals if goal.get("status") != "Completed"]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📚 Starlore", f"{len(files)} Notes")
    col2.metric("🎯 North Star", f"{len(active_goals)} Active Goals")
    col3.metric("💧 Dewdrop", f"{water.get('water_intake', 0)} ml")
    bmi_value = bloom.get("bmi")
    col4.metric("💪 Bloom", f"BMI {bmi_value}" if bmi_value is not None else "BMI --")

    st.divider()
    st.subheader("🌙 Today's Focus")
    if active_goals:
        for goal in active_goals[:3]:
            st.checkbox(goal.get("title", "Untitled goal"), key=f"focus_goal_{goal.get('id')}")
    else:
        st.info("Add a goal in North Star to create your focus list.")

    remaining_water = max(water.get("daily_goal", 0) - water.get("water_intake", 0), 0)
    if remaining_water:
        st.caption(f"💧 Hydration reminder: {remaining_water} ml remains for today’s goal.")
    st.caption("Built with Streamlit + FastAPI. AI recommendations are added only when a real AI endpoint is connected.")


def render_starlore() -> None:
    st.title("📚 Starlore")
    st.write("Your AI-powered knowledge vault")
    st.divider()
    st.subheader("📤 Upload Notes")
    uploaded_file = st.file_uploader("Choose a file", type=["pdf", "txt", "docx", "md", "pptx"])
    if uploaded_file and st.button("📤 Upload File"):
        result = api_request(
            "POST", "/upload-file",
            files={"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)},
        )
        if result is not None:
            rerun_after_success("File uploaded successfully.")

    st.divider()
    st.subheader("📂 My Files")
    search_query = st.text_input("🔍 Search filenames, subjects, or tags").strip().lower()
    sort_option = st.selectbox("Sort by", ["Subject", "A-Z", "Newest First"])
    files = api_request("GET", "/files")
    if files is None:
        return
    if not files:
        st.info("No files uploaded yet.")
        return

    st.metric("Total Files", len(files))
    if sort_option == "A-Z":
        files.sort(key=lambda item: item.get("file_name", "").lower())
    elif sort_option == "Newest First":
        files.sort(key=lambda item: item.get("id", 0), reverse=True)
    else:
        files.sort(key=lambda item: (item.get("subject") or "Uncategorized").lower())

    filtered_files = []
    for file in files:
        text = " ".join(str(file.get(field, "")) for field in ("file_name", "title", "subject", "tags")).lower()
        if not search_query or search_query in text:
            filtered_files.append(file)
    if not filtered_files:
        st.info("No files match your search.")
        return

    for file in filtered_files:
        name = file.get("title") or file.get("file_name") or "Untitled file"
        with st.expander(f"📄 {name}"):
            st.write(f"**Type:** {file.get('file_type', 'Unknown')}")
            st.write(f"**Subject:** {file.get('subject') or 'Uncategorized'}")
            st.write(f"**Tags:** {file.get('tags') or 'None'}")
            summary = file.get("summary")
            if summary and summary != "Not Generated Yet":
                st.write("**Summary**")
                st.write(summary)
            else:
                st.warning("Summary not generated yet.")
                if st.button("✨ Generate Summary", key=f"summary_{file.get('id')}"):
                    result = api_request("POST", f"/generate-file-summary/{file.get('id')}")
                    if result is not None:
                        rerun_after_success("Summary generated.")

            st.markdown("**🤖 AI Study Actions**")
            action = st.selectbox(
                "Choose an action",
                ["Explain simply", "Create flashcards", "Create quiz", "Interview questions", "Study plan"],
                key=f"study_action_{file.get('id')}",
            )
            if st.button("✨ Run AI Action", key=f"study_run_{file.get('id')}"):
                result = api_request(
                    "POST",
                    "/ai/study-action",
                    json={"file_id": file.get("id"), "action": action},
                )
                if result is not None:
                    st.write(result.get("response", result.get("result", "AI result received.")))

    st.divider()
    st.subheader("🔎 Ask your knowledge vault")
    st.caption("Starlore retrieves relevant chunks from your indexed documents before answering.")
    user_id = st.session_state.get("user_id", 1)
    index_col, query_col = st.columns([1, 2])
    with index_col:
        if st.button("🧩 Index My Vault"):
            result = api_request("POST", "/starlore/reindex", json={"user_id": user_id})
            if result is not None:
                st.success(f"Indexed {result.get('chunks_indexed', 0)} document chunks.")
    with query_col:
        vault_question = st.text_input(
            "Ask a question about your uploaded material",
            placeholder="Explain what my notes say about gradient descent.",
            key="vault_question",
        )
        if st.button("✨ Ask Starlore"):
            if not vault_question.strip():
                st.warning("Ask a question first.")
            else:
                result = api_request(
                    "POST",
                    "/starlore/query",
                    json={"question": vault_question.strip(), "user_id": user_id},
                )
                if result is not None:
                    st.write(result.get("response", "No answer returned."))
                    sources = result.get("sources", [])
                    if sources:
                        st.caption("Grounded in: " + ", ".join(sources))


def render_north_star() -> None:
    st.title("🎯 North Star")
    st.write("Track your goals and progress")
    st.divider()
    st.subheader("➕ Add Goal")
    with st.form("add_goal_form", clear_on_submit=True):
        title = st.text_input("Goal Title")
        description = st.text_area("Description")
        category = st.selectbox("Category", ["Career", "Learning", "Health", "Personal", "Finance"])
        priority = st.selectbox("Priority", ["High", "Medium", "Low"])
        deadline = st.date_input("Deadline")
        submitted = st.form_submit_button("➕ Add Goal")
    if submitted:
        if not title.strip():
            st.warning("A goal title is required.")
        else:
            result = api_request("POST", "/add-goal", json={"title": title.strip(), "description": description.strip(), "category": category, "priority": priority, "deadline": str(deadline)})
            if result is not None:
                rerun_after_success("Goal added successfully.")

    st.divider()
    st.subheader("🎯 My Goals")
    goals = api_request("GET", "/goals")
    if goals is None:
        return
    st.metric("Total Goals", len(goals))
    if not goals:
        st.info("Your North Star is ready when you add your first goal.")
        return
    for goal in goals:
        goal_id = goal.get("id")
        with st.expander(f"🎯 {goal.get('title', 'Untitled goal')}"):
            st.write(goal.get("description") or "No description provided.")
            st.caption(f"{goal.get('category', 'Uncategorized')} · {goal.get('priority', 'No priority')} · Due {goal.get('deadline', 'No deadline')}")
            progress = max(0, min(int(goal.get("progress", 0)), 100))
            st.progress(progress / 100, text=f"{progress}% · {goal.get('status', 'Active')}")
            new_progress = st.slider("Update progress", 0, 100, progress, key=f"progress_{goal_id}")
            left, middle, right = st.columns(3)
            if left.button("📈 Save", key=f"save_{goal_id}"):
                if api_request("PUT", f"/update-progress/{goal_id}", params={"progress": new_progress}) is not None:
                    rerun_after_success("Goal progress updated.")
            if middle.button("✅ Complete", key=f"complete_{goal_id}"):
                if api_request("PUT", f"/complete-goal/{goal_id}") is not None:
                    rerun_after_success("Goal completed.")
            if right.button("🗑 Delete", key=f"delete_{goal_id}"):
                if api_request("DELETE", f"/delete-goal/{goal_id}") is not None:
                    rerun_after_success("Goal deleted.")

    st.divider()
    st.subheader("🤖 AI Goal Planner")
    st.write("Turn a large goal into milestones, a roadmap, and practical next actions.")
    planner_goal = st.text_input(
        "Goal for the AI planner",
        placeholder="Example: Become an ML Engineer in 6 months",
        key="planner_goal",
    )
    planner_deadline = st.selectbox(
        "Target timeline",
        ["1 month", "3 months", "6 months", "1 year"],
        key="planner_timeline",
    )
    if st.button("🧭 Build AI Roadmap"):
        if not planner_goal.strip():
            st.warning("Enter a goal first.")
        else:
            result = api_request(
                "POST",
                "/ai/goal-planner",
                json={"goal": planner_goal.strip(), "timeline": planner_deadline},
            )
            if result is not None:
                st.success("AI roadmap generated.")
                st.write(result.get("response", result.get("roadmap", result)))


def render_dewdrop() -> None:
    st.title("💧 Dewdrop")
    st.write("Grow your hydration forest.")
    water = api_request("GET", "/water-today")
    if water is None:
        return
    intake, goal = water.get("water_intake", 0), max(water.get("daily_goal", 1), 1)
    percentage = min(int((intake / goal) * 100), 100)
    remaining = max(goal - intake, 0)
    col1, col2, col3 = st.columns(3)
    col1.metric("💧 Intake", f"{intake} ml")
    col2.metric("🎯 Goal", f"{goal} ml")
    col3.metric("📉 Remaining", f"{remaining} ml")
    left, right = st.columns([2, 1])
    stages = [(20, SEED_GIF, "Keep going! Your seed is sprouting 🌱"), (40, PLANT_GIF, "Your plant is growing! 🌿"), (60, TREE_GIF, "Nice! Your tree is taking shape 🌳"), (80, TREE_GIF, "Almost there! Your tree is thriving 🌲"), (100, FLOWER_TREE_GIF, "Beautiful! Your tree is flowering 🌸")]
    image_path, message = FRUIT_TREE_GIF, "Congratulations! Fruit tree achieved 🍎"
    for threshold, candidate_path, candidate_message in stages:
        if percentage < threshold:
            image_path, message = candidate_path, candidate_message
            break
    with left:
        st.progress(percentage / 100, text=f"Hydration progress: {percentage}%")
        st.success(message)
    with right:
        render_image(image_path, "🌳 Your hydration tree will appear when Dewdrop GIF assets are copied to assets/dewdrop/.")

    st.divider()
    st.subheader("💧 Add Water")
    buttons = st.columns(3)
    for column, amount in zip(buttons, (250, 500, 1000)):
        if column.button(f"💧 +{amount}") and api_request("POST", "/add-water", params={"amount": amount}) is not None:
            st.rerun()
    custom_amount = st.number_input("Custom amount (ml)", min_value=1, value=250, step=50)
    if st.button("➕ Add Custom Water") and api_request("POST", "/add-water", params={"amount": custom_amount}) is not None:
        st.rerun()
    new_goal = st.selectbox("Daily water goal (ml)", [2000, 2500, 3000, 3500, 4000, 5000], index=2)
    if st.button("💾 Update Goal") and api_request("PUT", "/update-water-goal", params={"goal": new_goal}) is not None:
        rerun_after_success("Daily goal updated.")

    st.divider()
    streak = api_request("GET", "/streak") or {}
    achievements = api_request("GET", "/achievements") or {}
    forest = api_request("GET", "/forest") or []
    history = api_request("GET", "/water-history") or []
    st.metric("🔥 Hydration Streak", f"{streak.get('streak', 0)} days")
    st.subheader("🏆 Achievements")
    for achievement in achievements.get("achievements", []):
        st.success(achievement)
    if not achievements.get("achievements"):
        st.info("No achievements yet.")
    st.subheader("🌳 My Forest")
    st.markdown("## " + " ".join(item.get("tree", "🌳") for item in forest) if forest else "Your forest is empty.")
    st.subheader("📅 Water History")
    for record in reversed(history):
        st.write(f"{record.get('date')} → {record.get('water_intake')} ml / {record.get('daily_goal')} ml")


def bmi_status(bmi: float) -> str:
    if bmi < 18.5:
        return "🔵 Underweight"
    if bmi < 25:
        return "🟢 Healthy Weight"
    if bmi < 30:
        return "🟠 Overweight"
    return "🔴 Obese"


def render_bloom() -> None:
    st.title("💪 Bloom")
    st.write("Track your fitness and wellness journey.")
    st.caption("Bloom supports general wellness tracking; it is not medical advice or diagnosis.")
    st.divider()
    st.subheader("📏 BMI Calculator")
    with st.form("bmi_form"):
        height = st.number_input("Height (cm)", 100, 250, 170)
        weight = st.number_input("Weight (kg)", 20, 300, 70)
        goal_weight = st.number_input("Goal weight (kg)", 20, 300, 65)
        fitness_goal = st.selectbox("🎯 Fitness goal", ["Weight Loss", "Muscle Gain", "General Fitness"])
        save_bmi = st.form_submit_button("💾 Save BMI")
    if save_bmi:
        result = api_request("POST", "/save-bmi", params={"height": height, "weight": weight, "goal_weight": goal_weight, "fitness_goal": fitness_goal})
        if result is not None:
            rerun_after_success(f"BMI saved: {result.get('bmi', 'calculated')}")

    st.subheader("🚶 Add Activity")
    activity_col, walk_col = st.columns(2)
    with activity_col:
        steps = st.number_input("Steps to add", min_value=1, value=1000, step=100)
        if st.button("👣 Add Steps") and api_request("POST", "/add-steps", params={"steps": steps}) is not None:
            rerun_after_success("Steps added.")
    with walk_col:
        kilometers = st.number_input("Walking distance (km)", min_value=0.1, value=1.0, step=0.1)
        st.caption(f"Estimated steps: {int(kilometers * 1300):,} (approximation; stride length varies)")
        if st.button("🚶 Add Walking") and api_request("POST", "/add-walk", params={"km": kilometers}) is not None:
            rerun_after_success("Walking activity added.")

    data = api_request("GET", "/bloom-data")
    if data is None:
        return
    if not data:
        st.info("Save your BMI details to start your Bloom dashboard.")
        return
    bmi = float(data.get("bmi", 0))
    st.divider()
    st.subheader("💚 Fitness Dashboard")
    cols = st.columns(4)
    cols[0].metric("BMI", f"{bmi:.1f}")
    cols[1].metric("Weight", f"{data.get('weight', '--')} kg")
    cols[2].metric("Goal", f"{data.get('goal_weight', '--')} kg")
    cols[3].metric("Steps", data.get("steps", 0))
    st.info(f"🎯 Goal: {data.get('fitness_goal', 'General Fitness')}\n\nBMI category: {bmi_status(bmi)} (a general screening category, not a diagnosis)")
    step_goal = max(data.get("step_goal", 1), 1)
    st.progress(min(data.get("steps", 0) / step_goal, 1.0), text=f"Daily steps: {data.get('steps', 0):,} / {step_goal:,}")
    score = api_request("GET", "/bloom-score") or {}
    streak = api_request("GET", "/bloom-streak") or {}
    achievements = api_request("GET", "/bloom-achievements") or {}
    metrics = st.columns(2)
    metrics[0].metric("🌱 Bloom Score", f"{score.get('score', 0)}/100")
    metrics[1].metric("🔥 Workout Streak", f"{streak.get('streak', 0)} days")
    st.caption("Bloom Score reflects app engagement and wellness activity, not medical health.")
    st.subheader("🏆 Achievements")
    for achievement in achievements.get("achievements", []):
        st.success(achievement)
    if not achievements.get("achievements"):
        st.info("No achievements yet.")

    # Progress charts use the existing Bloom data/history endpoint when available.
    st.divider()
    st.subheader("📊 Progress")
    history = api_request("GET", "/bloom-history") or []

    if history:
        try:
            df = pd.DataFrame(history)
            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"], errors="coerce")
                df = df.sort_values("date")

            chart_cols = [c for c in ["weight", "steps", "bmi"] if c in df.columns]
            for chart_col in chart_cols:
                chart_df = df[["date", chart_col]].dropna().set_index("date")
                if not chart_df.empty:
                    st.line_chart(chart_df)
        except Exception:
            st.info("Progress data is available, but a chart could not be displayed yet.")
    else:
        st.info("Keep recording your activity and weight to unlock progress charts.")

    st.subheader("🤖 AI Fitness Coach")
    st.caption("General wellness suggestions only — not medical advice.")
    coach_goal = st.selectbox(
        "What do you want help with?",
        ["Workout routine", "Walking & steps", "Weight-management habits", "General fitness"],
        key="coach_goal",
    )
    coach_context = st.text_area(
        "Anything you want your coach to consider?",
        placeholder="Example: I have 30 minutes in the evening and prefer beginner-friendly workouts.",
        key="coach_context",
    )

    if st.button("✨ Ask AI Fitness Coach"):
        payload = {
            "goal": coach_goal,
            "context": coach_context.strip(),
            "fitness_goal": data.get("fitness_goal", "General Fitness"),
            "steps": data.get("steps", 0),
            "step_goal": data.get("step_goal", 10000),
            "weight": data.get("weight"),
            "goal_weight": data.get("goal_weight"),
            "bmi": bmi,
        }
        result = api_request("POST", "/ai/fitness-coach", json=payload)
        if result is not None:
            st.success(result.get("response", result.get("recommendation", "Coach response received.")))


def render_cloudhaven() -> None:
    st.title("🧠 Cloudhaven")
    st.write("Mental wellness and stress management.")
    st.info("Cloudhaven is a wellness space, not a replacement for professional mental-health care.")
    user_id = st.session_state.get("user_id", 1)
    today = api_request("GET", "/cloudhaven/today", params={"user_id": user_id}) or {}

    with st.form("cloudhaven_check_in"):
        moods = ["😔 Low", "😐 Okay", "🙂 Good", "😊 Great", "🌟 Excellent"]
        mood = st.selectbox("How are you feeling?", moods, index=moods.index(today.get("mood")) if today.get("mood") in moods else 1)
        stress = st.slider("Stress level", 1, 10, int(today.get("stress", 5)))
        energy = st.slider("Energy level", 1, 10, int(today.get("energy", 5)))
        reflection = st.text_area("A private reflection for today", value=today.get("reflection", ""), placeholder="What is on your mind?")
        saved = st.form_submit_button("☁️ Save Check-in")
    if saved:
        result = api_request(
            "POST",
            "/cloudhaven/check-in",
            json={"mood": mood, "stress": stress, "energy": energy, "reflection": reflection, "user_id": user_id},
        )
        if result is not None:
            rerun_after_success("Your check-in was saved.")

    if today:
        metrics = st.columns(3)
        metrics[0].metric("Mood", today.get("mood", "—"))
        metrics[1].metric("Stress", f"{today.get('stress', 0)}/10")
        metrics[2].metric("Wellness score", f"{today.get('wellness_score', 0)}/100")

    if mood in ("😔 Low",) or stress >= 8:
        st.write("Try a gentle reset: breathe in for 4, hold for 4, and exhale for 6—repeat five times.")

    history = api_request("GET", "/cloudhaven/history", params={"user_id": user_id}) or []
    if history:
        history_df = pd.DataFrame(history)
        if {"date", "wellness_score"}.issubset(history_df.columns):
            history_df["date"] = pd.to_datetime(history_df["date"], errors="coerce")
            st.line_chart(history_df.dropna(subset=["date"]).set_index("date")[["wellness_score"]])

    st.subheader("✨ Supportive reflection")
    if st.button("Ask Cloudhaven for a reflection"):
        result = api_request(
            "POST",
            "/ai/cloudhaven",
            json={"mood": mood, "stress": stress, "energy": energy, "reflection": reflection},
        )
        if result is not None:
            st.write(result.get("response", "No reflection returned."))


def render_lumi() -> None:
    st.title("✨ Lumi")
    st.write("Your personal AI companion.")
    st.caption("Lumi is designed to eventually combine your goals, learning, fitness, and personal context.")

    if "lumi_messages" not in st.session_state:
        st.session_state.lumi_messages = []

    for role, content in st.session_state.lumi_messages:
        with st.chat_message(role):
            st.write(content)

    message = st.chat_input("What should I focus on today?")
    if message:
        st.session_state.lumi_messages.append(("user", message))
        with st.chat_message("user"):
            st.write(message)

        result = api_request(
            "POST",
            "/ai/lumi",
            json={"message": message, "user_id": st.session_state.get("user_id", 1)},
        )
        response_text = None if result is None else result.get("response", "Lumi responded.")
        if response_text:
            st.session_state.lumi_messages.append(("assistant", response_text))
            with st.chat_message("assistant"):
                st.write(response_text)


def render_tomorrowland() -> None:
    # =========================================================
    # TOMORROWLAND — FUTURE SELF PLANNER
    # =========================================================

    # ---------------------------------------------------------
    # CUSTOM CSS
    # ---------------------------------------------------------
    st.markdown(
        """
        <style>

        /* ================================
           HERO
        ================================= */

        .tl-hero {
            position: relative;
            padding: 34px 36px;
            margin: 8px 0 28px 0;
            border-radius: 26px;
            background:
                radial-gradient(circle at 85% 20%, rgba(139,124,246,0.28), transparent 30%),
                radial-gradient(circle at 15% 80%, rgba(90,180,255,0.12), transparent 30%),
                linear-gradient(135deg, #151225 0%, #241d43 52%, #11111d 100%);
            border: 1px solid rgba(255,255,255,0.10);
            box-shadow: 0 18px 45px rgba(0,0,0,0.20);
            overflow: hidden;
        }

        .tl-hero::after {
            content: "✦";
            position: absolute;
            right: 34px;
            top: 22px;
            font-size: 70px;
            opacity: 0.08;
        }

        .tl-eyebrow {
            font-size: 13px;
            letter-spacing: 2px;
            text-transform: uppercase;
            color: #aaa2d6;
            font-weight: 700;
            margin-bottom: 8px;
        }

        .tl-title {
            font-size: 38px;
            font-weight: 850;
            line-height: 1.15;
            margin-bottom: 10px;
        }

        .tl-subtitle {
            font-size: 16px;
            line-height: 1.65;
            color: #c8c2df;
            max-width: 720px;
        }


        /* ================================
           SECTION LABELS
        ================================= */

        .tl-section-label {
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            color: #9e96c9;
            margin-bottom: 5px;
        }

        .tl-section-title {
            font-size: 24px;
            font-weight: 800;
            margin-bottom: 5px;
        }

        .tl-section-description {
            color: #a8a3b8;
            margin-bottom: 18px;
        }


        /* ================================
           VISION CARD
        ================================= */

        .tl-vision-card {
            padding: 22px;
            border-radius: 20px;
            background: linear-gradient(
                145deg,
                rgba(255,255,255,0.055),
                rgba(255,255,255,0.025)
            );
            border: 1px solid rgba(255,255,255,0.09);
            margin-bottom: 16px;
        }

        .tl-card-heading {
            font-size: 17px;
            font-weight: 750;
            margin-bottom: 6px;
        }

        .tl-card-text {
            color: #aaa5b8;
            line-height: 1.55;
            font-size: 14px;
        }


        /* ================================
           TIMELINE
        ================================= */

        .tl-timeline {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 8px;
            margin: 22px 0 8px 0;
        }

        .tl-step {
            flex: 1;
            text-align: center;
            position: relative;
        }

        .tl-step-icon {
            width: 48px;
            height: 48px;
            margin: 0 auto 9px auto;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            background: rgba(139,124,246,0.13);
            border: 1px solid rgba(139,124,246,0.28);
            font-size: 21px;
        }

        .tl-step-title {
            font-size: 13px;
            font-weight: 800;
        }

        .tl-step-caption {
            color: #898497;
            font-size: 11px;
            margin-top: 3px;
        }


        /* ================================
           QUOTE
        ================================= */

        .tl-quote {
            padding: 20px 22px;
            margin: 8px 0 20px 0;
            border-radius: 16px;
            background: linear-gradient(
                90deg,
                rgba(139,124,246,0.12),
                rgba(139,124,246,0.035)
            );
            border-left: 4px solid #8b7cf6;
            color: #d7d2e7;
            font-size: 15px;
            line-height: 1.6;
        }


        /* ================================
           ACTION CARDS
        ================================= */

        .tl-action-card {
            min-height: 150px;
            padding: 22px;
            border-radius: 20px;
            background: linear-gradient(
                145deg,
                rgba(255,255,255,0.055),
                rgba(255,255,255,0.018)
            );
            border: 1px solid rgba(255,255,255,0.08);
            transition: transform 0.2s ease, border-color 0.2s ease;
        }

        .tl-action-icon {
            font-size: 27px;
            margin-bottom: 10px;
        }

        .tl-action-title {
            font-size: 17px;
            font-weight: 800;
            margin-bottom: 7px;
        }

        .tl-action-text {
            color: #aaa5b8;
            font-size: 13px;
            line-height: 1.55;
        }


        /* ================================
           FUTURE SELF CARD
        ================================= */

        .tl-future-card {
            padding: 24px;
            border-radius: 22px;
            background:
                radial-gradient(circle at 90% 10%, rgba(139,124,246,0.15), transparent 28%),
                linear-gradient(145deg, #18152a, #12121d);
            border: 1px solid rgba(139,124,246,0.18);
            margin-bottom: 18px;
        }

        .tl-future-label {
            color: #aaa2d6;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1.4px;
            font-weight: 800;
            margin-bottom: 10px;
        }

        .tl-future-text {
            font-size: 17px;
            line-height: 1.7;
            color: #e1ddec;
        }


        /* ================================
           AI ANSWER
        ================================= */

        .tl-ai-answer {
            padding: 20px;
            border-radius: 18px;
            background: rgba(139,124,246,0.06);
            border: 1px solid rgba(139,124,246,0.14);
            margin-top: 15px;
        }


        /* ================================
           FOOTER
        ================================= */

        .tl-footer {
            text-align: center;
            color: #777286;
            font-size: 12px;
            padding: 24px 0 8px 0;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )

    # ---------------------------------------------------------
    # PAGE HEADER
    # ---------------------------------------------------------

    st.markdown(
        """
        <div class="tl-hero">
            <div class="tl-eyebrow">LUMI · FUTURE PLANNING</div>
            <div class="tl-title">🔮 Meet Your Future Self</div>
            <div class="tl-subtitle">
                Describe the person you want to become.
                Tomorrowland turns that vision into a practical roadmap,
                milestones, habits and next actions.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---------------------------------------------------------
    # FUTURE VISION
    # ---------------------------------------------------------

    st.markdown(
        """
        <div class="tl-section-label">01 · VISION</div>
        <div class="tl-section-title">🌌 Your Future Vision</div>
        <div class="tl-section-description">
            Start with the destination. Tomorrowland will help design the path.
        </div>
        """,
        unsafe_allow_html=True,
    )

    vision = st.text_area(
        "Who do you want to become?",
        placeholder=(
            "Example: I want to become an ML Engineer in 6 months, "
            "build strong ML and deep learning skills, complete "
            "portfolio projects, become interview ready and get a job."
        ),
        height=150,
        key="tomorrowland_vision",
    )

    col1, col2 = st.columns(2)

    with col1:
        horizon = st.selectbox(
            "🗓️ Planning Horizon",
            ["1 month", "3 months", "6 months", "1 year"],
            index=2,
            key="tomorrowland_horizon",
        )

    with col2:
        focus = st.selectbox(
            "🎯 Main Future Focus",
            [
                "Career",
                "Skills & Learning",
                "Projects",
                "Career + Skills",
                "Personal Growth",
                "Health & Lifestyle",
            ],
            key="tomorrowland_focus",
        )

    # ---------------------------------------------------------
    # GENERATE
    # ---------------------------------------------------------

    st.markdown("<br>", unsafe_allow_html=True)

    if st.button(
        "✨ Design My Future Roadmap",
        use_container_width=True,
        key="tomorrowland_generate",
    ):
        if not vision.strip():
            st.warning("Tell Tomorrowland who you want to become first.")
        else:

            prompt = f"""
You are the Future Planning Agent inside Lumi.

Create a personalized and practical future roadmap.

USER FUTURE VISION:
{vision}

PLANNING HORIZON:
{horizon}

MAIN FOCUS:
{focus}

Create these sections:

## 🌟 Future Self
Describe who the user is becoming.

## 🧭 Long-Term Direction
Explain the main direction.

## 🗺️ Roadmap
Create milestones for:
- Now
- 1 Month
- 3 Months
- 6 Months
- 1 Year

Adapt the plan to the requested horizon.

## 🎯 Key Milestones
Give measurable achievements.

## 🚀 Immediate Action Plan
Give concrete actions the user can start now.

## 🧠 Skills to Build
Identify the skills required.

## 🔥 Habits
Give 3-5 useful habits.

## ⚠️ Risks
Identify likely obstacles and practical solutions.

## 📊 Success Indicators
Explain how progress can be measured.

Use available Lumi context when useful.
Do not invent personal information.
Be specific, realistic and actionable.
"""

            with st.spinner(
                "✨ Tomorrowland is designing your future..."
            ):
                result = api_request(
                    "POST",
                    "/ai/lumi",
                    json={
                        "message": prompt,
                        "user_id": 1,
                    },
                )

            if result:
                st.session_state["tomorrowland_plan"] = result.get(
                    "response",
                    "No future plan was generated.",
                )

                st.session_state["tomorrowland_vision_saved"] = vision
                st.session_state["tomorrowland_horizon_saved"] = horizon
                st.session_state["tomorrowland_focus_saved"] = focus

                st.success("✨ Your future roadmap is ready!")

    # ---------------------------------------------------------
    # ROADMAP
    # ---------------------------------------------------------

    plan = st.session_state.get("tomorrowland_plan")

    if plan:

        st.divider()

        st.markdown(
            """
            <div class="tl-section-label">02 · JOURNEY</div>
            <div class="tl-section-title">🗺️ Your Future Journey</div>
            <div class="tl-section-description">
                Every future version of you starts with a small action today.
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Timeline
        timeline = st.columns(5)

        steps = [
            ("🌱", "NOW", "Starting point"),
            ("🌿", "1 MONTH", "Foundation"),
            ("🌳", "3 MONTHS", "Growth"),
            ("🌸", "6 MONTHS", "Transformation"),
            ("✨", "1 YEAR", "Future self"),
        ]

        for column, (icon, title, caption) in zip(timeline, steps):
            with column:
                st.markdown(
                    f"""
                    <div class="tl-step">
                        <div class="tl-step-icon">{icon}</div>
                        <div class="tl-step-title">{title}</div>
                        <div class="tl-step-caption">{caption}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.progress(
            0.0,
            text="🌱 Journey progress · Ready to begin",
        )

        # -----------------------------------------------------
        # TABS
        # -----------------------------------------------------

        tab1, tab2, tab3 = st.tabs(
            [
                "🌌 Future Plan",
                "🚀 Action Center",
                "✨ Future Self",
            ]
        )

        # =====================================================
        # TAB 1 — PLAN
        # =====================================================

        with tab1:

            st.markdown(
                """
                <div class="tl-quote">
                    ✨ <strong>Your future is built by what you repeatedly
                    do today.</strong>
                    <br>
                    The roadmap below is your AI-generated direction.
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(plan)

        # =====================================================
        # TAB 2 — ACTION CENTER
        # =====================================================

        with tab2:

            st.markdown(
                """
                <div class="tl-section-title">
                    🚀 Turn Your Vision Into Action
                </div>
                <div class="tl-section-description">
                    Your future roadmap becomes powerful when it connects
                    with the rest of your Lumi.
                </div>
                """,
                unsafe_allow_html=True,
            )

            action1, action2, action3 = st.columns(3)

            with action1:
                st.markdown(
                    """
                    <div class="tl-action-card">
                        <div class="tl-action-icon">🎯</div>
                        <div class="tl-action-title">North Star</div>
                        <div class="tl-action-text">
                            Turn your future vision into measurable goals
                            and milestones.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with action2:
                st.markdown(
                    """
                    <div class="tl-action-card">
                        <div class="tl-action-icon">📚</div>
                        <div class="tl-action-title">Starlore</div>
                        <div class="tl-action-text">
                            Build the knowledge and skills required to
                            reach your future.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with action3:
                st.markdown(
                    """
                    <div class="tl-action-card">
                        <div class="tl-action-icon">📈</div>
                        <div class="tl-action-title">Progress</div>
                        <div class="tl-action-text">
                            Track execution and adjust your roadmap as
                            you grow.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("<br>", unsafe_allow_html=True)

            st.markdown("### 🔥 Your Current Direction")

            current_focus = st.session_state.get(
                "tomorrowland_focus_saved",
                focus,
            )

            current_horizon = st.session_state.get(
                "tomorrowland_horizon_saved",
                horizon,
            )

            c1, c2 = st.columns(2)

            with c1:
                st.info(
                    f"🎯 **Main focus**\n\n{current_focus}"
                )

            with c2:
                st.info(
                    f"🗓️ **Planning horizon**\n\n{current_horizon}"
                )

            st.markdown("### 🌱 Commitment")

            st.checkbox(
                "I understand my next action",
                key="tomorrowland_action_understood",
            )

            st.checkbox(
                "I will work on this consistently",
                key="tomorrowland_commitment",
            )

        # =====================================================
        # TAB 3 — FUTURE SELF
        # =====================================================

        with tab3:

            st.markdown(
                """
                <div class="tl-section-title">
                    ✨ Future Self Snapshot
                </div>
                <div class="tl-section-description">
                    A snapshot of the person you are working toward becoming.
                </div>
                """,
                unsafe_allow_html=True,
            )

            saved_vision = st.session_state.get(
                "tomorrowland_vision_saved",
                vision,
            )

            if saved_vision:

                st.markdown(
                    f"""
                    <div class="tl-future-card">
                        <div class="tl-future-label">
                            MY FUTURE VISION
                        </div>
                        <div class="tl-future-text">
                            {saved_vision}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            metric1, metric2, metric3, metric4 = st.columns(4)

            metric1.metric(
                "🗓️ Horizon",
                st.session_state.get(
                    "tomorrowland_horizon_saved",
                    horizon,
                ),
            )

            metric2.metric(
                "🎯 Focus",
                st.session_state.get(
                    "tomorrowland_focus_saved",
                    focus,
                ),
            )

            metric3.metric(
                "🗺️ Roadmap",
                "Ready",
            )

            metric4.metric(
                "🚀 Status",
                "Started",
            )

    # ---------------------------------------------------------
    # ASK FUTURE SELF
    # ---------------------------------------------------------

    st.divider()

    st.markdown(
        """
        <div class="tl-section-label">03 · CONVERSATION</div>
        <div class="tl-section-title">💫 Ask Your Future Self</div>
        <div class="tl-section-description">
            When you are unsure what to do next, ask the version of you
            who already knows where you are going.
        </div>
        """,
        unsafe_allow_html=True,
    )

    future_question = st.text_input(
        "Your question",
        placeholder="What should I focus on this month?",
        key="tomorrowland_future_question",
    )

    if st.button(
        "🔮 Ask Future Self",
        use_container_width=True,
        key="tomorrowland_ask",
    ):

        if not future_question.strip():

            st.warning(
                "Ask your future self a question first."
            )

        elif not vision.strip():

            st.warning(
                "Create your future vision first."
            )

        else:

            question_prompt = f"""
You are the Future Agent of Lumi.

The user's future vision is:

{vision}

Planning horizon:
{horizon}

Primary focus:
{focus}

The user asks:

{future_question}

Answer as a thoughtful future-planning coach.

Use the user's future vision to give a personalized,
practical answer.

Include:

1. What matters most
2. Why it matters
3. What to do now
4. What to avoid
5. One concrete next action

Do not give generic motivational advice.
"""

            with st.spinner(
                "🔮 Consulting your future path..."
            ):

                answer_result = api_request(
                    "POST",
                    "/ai/lumi",
                    json={
                        "message": question_prompt,
                        "user_id": 1,
                    },
                )

            if answer_result:

                answer = answer_result.get(
                    "response",
                    "I couldn't generate an answer.",
                )

                st.markdown(
                    """
                    <div class="tl-ai-answer">
                        🌟 <strong>Your Future Self Says</strong>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown(answer)


   
   

    


st.sidebar.title("🌙 Lumi")
page = st.sidebar.radio("Navigate", ["🏠 Moonlight", "📚 Starlore", "🎯 North Star", "💧 Dewdrop", "💪 Bloom", "🧠 Cloudhaven", "✨ Lumi", "🔮 Tomorrowland"])

# Keep all eight modules in one consistent page-routing chain.
if page == "🏠 Moonlight":
    render_moonlight()
elif page == "📚 Starlore":
    render_starlore()
elif page == "🎯 North Star":
    render_north_star()
elif page == "💧 Dewdrop":
    render_dewdrop()
elif page == "💪 Bloom":
    render_bloom()
elif page == "🧠 Cloudhaven":
    render_cloudhaven()
elif page == "✨ Lumi":
    render_lumi()
elif page == "🔮 Tomorrowland":
    render_tomorrowland()
