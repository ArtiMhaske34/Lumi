"""Shared visual language for Lumi's eight workspaces."""
from html import escape
from datetime import date
import streamlit as st
from planner import plan


def theme():
    st.html("""<style>
    .stApp{background:#f6f6fc;color:#20213f}
    header[data-testid=stHeader]{background:transparent}
    [data-testid=stToolbar]{display:none}
    .stMainBlockContainer{max-width:1240px;padding:3.7rem 4% 5rem}
    [data-testid=stSidebar]{background:#191934}
    [data-testid=stSidebar] *{color:#f1efff!important}
    [data-testid=stSidebar] .stRadio label[data-baseweb=radio]{padding:9px 14px;border-radius:11px;width:100%;margin:0 0 3px}
    [data-testid=stSidebar] label[data-baseweb=radio]>div:first-child{display:none}
    [data-testid=stSidebar] label:has(input:checked){background:#514990}
    [data-testid=stSidebar] [data-testid=stExpander]{background:#28274b;border-color:#403e61}
    [data-testid=stSidebar] button{background:#302f54;border:none}
    [data-testid=stSidebar] .stRadio p{font-size:16px;letter-spacing:.2px}
    [data-testid=stForm], [data-testid=stExpander], [data-testid=stMetric]{background:white;border:1px solid #e6e4f2;border-radius:18px;padding:18px}
    [data-testid=stExpander]{padding:4px 10px}
    .stButton button,.stFormSubmitButton button{border-radius:12px;color:#fff;background:#5c4cd1;border:0;padding:10px 19px}
    .stButton button:hover,.stFormSubmitButton button:hover{background:#4436a4;color:white}
    .stApp h3{font-size:21px;letter-spacing:-.6px}
    .stMain [data-baseweb=input],.stMain [data-baseweb=textarea]{background:white;border:1px solid #dddaf0}
    .brand{font:700 34px Georgia;letter-spacing:-1px;margin:-20px 0 26px 9px}
    .eyebrow{font:700 11px Arial;letter-spacing:2px;color:#7264bd;text-transform:uppercase}
    .hero{isolation:isolate;position:relative;padding:32px 4%;border-radius:24px;background:linear-gradient(115deg,#201e50 15%,#49428d 63%,#9c81d1);overflow:hidden;margin-bottom:4px}
    .hero h1,.hero p,.hero .eyebrow{position:relative;z-index:1}
    .hero .eyebrow{color:#d6cfff}.hero h1{font:600 clamp(29px,3vw,46px) Georgia!important;color:white!important;letter-spacing:-1.3px;padding:13px 0 8px!important}
    .hero p{color:#e8e5ff;font-size:16px;margin:0;max-width:63%}
    .hero img{position:absolute;right:0;bottom:0;height:100%;z-index:0;pointer-events:none}
    .stat,.panel{background:white;border-radius:19px;padding:21px 23px;border:1px solid #e6e5f3}
    .stat b{display:block;font-size:29px;letter-spacing:-1px;margin-top:6px}
    .stat span,.muted{color:#666683;font-size:14px}
    .stat i{float:right;font:22px Georgia;background:#ece8ff;color:#6254c4;padding:7px 10px;border-radius:13px}
    .panel h2{font-size:23px!important;letter-spacing:-.7px;padding:7px 0 10px}
    .task{display:flex;align-items:center;gap:14px;padding:14px 0;border-top:1px solid #eeedf6;font-size:15px}
    .task b{color:#594bbb;min-width:67px;background:#f1efff;border-radius:9px;padding:6px;text-align:center;font-size:13px}
    .task:nth-of-type(3) b{color:#17766e;background:#dff7f0}
    .track{height:8px;border-radius:8px;background:#efeef8;overflow:hidden;margin:8px 0 19px}
    .track div{height:100%;background:linear-gradient(90deg,#6558d6,#a395fc);border-radius:8px}
    .reason{background:#f3f1ff;border-radius:14px;padding:14px;color:#524796;font-size:14px;margin-top:6px}
    @media(max-width:840px){.hero img{opacity:.28}.hero p{max-width:100%}.hero{padding:25px}.stat{padding:15px}}
    </style>""")


def hero(label, title, caption):
    stars = "".join(f'<circle cx="{(i*137)%415+85}" cy="{(i*i*31)%128}" r="{1+i%3*.35}" fill="#fff" opacity=".7"/>' for i in range(34))
    import base64
    art = f"""<svg viewBox="0 0 500 210" xmlns="http://www.w3.org/2000/svg">
    {stars}<circle cx="355" cy="88" r="83" fill="#fff1d9" opacity=".08"/><circle cx="355" cy="88" r="65" fill="#fff1d9" opacity=".13"/>
    <circle cx="355" cy="88" r="48" fill="#ffedc6"/><path fill="#a395df" d="M80 210L230 128 264 150 320 107 373 145 433 96 500 143V210Z"/>
    <path d="M0 210L173 154 208 165 289 126 351 161 415 130 500 83V210Z" fill="#6258a7"/>
    <path d="M0 210Q160 140 286 180T500 135V210Z" fill="#393573"/>
    <path d="M153 210Q290 201 500 143V210Z" fill="#25244f"/>
    </svg>"""
    src = base64.b64encode(art.encode()).decode()
    st.html(f"""<div class="hero"><div class="eyebrow">{escape(label)}</div><h1>{escape(title)}</h1><p>{escape(caption)}</p>
    <img alt="" src="data:image/svg+xml;base64,{src}"></div>""")


def dashboard(api):
    goals = api("GET", "/goals") or []
    files = api("GET", "/files") or []
    energy = (api("GET", "/cloudhaven/today") or {}).get("energy")
    data = plan(goals, files, energy)
    name = st.session_state.profile.split()[0]
    hero("Moonlight    /    " + date.today().strftime("%A, %d %B"), f"Welcome back, {name}.",
         "Your next study session is ready." if data else "Set a goal in North Star to build your first study session.")
    active = data["active"] if data else []
    for col, (icon, label, value) in zip(st.columns(4), [
        ("◎", "Active goals", len(active)), ("▤", "Study files", len(files)),
        ("ϟ", "Energy", f"{energy}/10" if energy else "—"),
        ("◷", "Session", str(data["duration"]) + " min" if data else "—")]):
        col.html(f'<div class="stat"><i>{icon}</i><span>{label}</span><b>{value}</b></div>')
    if not data:
        st.info("Add a deadline, upload course notes in Starlore and optionally check in with Cloudhaven.")
        return
    left, right = st.columns([1.35, 1])
    rows = "".join(f'<div class="task"><b>{mins} min</b>{escape(task)}</div>' for mins, task in data["tasks"])
    goal = data["goal"]
    days = data["days"]
    due = f"Due in {days} days" if days > 1 else ("Due tomorrow" if days == 1 else "Due today" if not days else "Past due")
    why = f"{due} · {goal['progress']}% complete. Earliest due date first."
    if energy and energy <= 4:
        why += " Your energy check-in shortened the focus blocks."
    if data["source"]:
        why += " The file title matches this goal."
    left.html(f"""<div class="panel"><div class="eyebrow">Today's focus</div><h2>{escape(goal['title'])}</h2>
    {rows}<div class="reason"><strong>Why this plan?</strong> {why}</div></div>""")
    bars = "".join(f"""<div style="font-size:15px"><b style="float:right">{g['progress']}%</b>{escape(g['title'])}</div>
    <div class="track"><div style="width:{int(g['progress'])}%"></div></div>""" for g in active[:4])
    right.html(f'<div class="panel"><div class="eyebrow">North Star</div><h2>Goal progress</h2>{bars}<span class="muted">Update progress in North Star.</span></div>')
    with right:
        st.caption("Your plan is a suggestion. It never changes saved goals.")
        if st.button("Start focus session", width="stretch"):
            st.session_state.session_id = (goal["id"], date.today())
    if st.session_state.get("session_id") == (goal["id"], date.today()):
        for i, (_, task) in enumerate(data["tasks"]):
            st.checkbox(task, key=f"task_{date.today()}_{goal['id']}_{i}")

