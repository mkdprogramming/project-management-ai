"""Project Management AI — Jira-like projects, tasks, sprints & Kanban.

FastAPI + SQLite. AI features are local heuristics (see src/ai.py).
"""
import os
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from src.db import ensure_db, row_to_dict
from src import ai

app = FastAPI(title="Project Management AI", version="1.0.0",
              description="Jira-like project management with AI sprint planning and risk prediction (local heuristic).")

class ProjectIn(BaseModel):
    name: str = Field(min_length=2)
    key: str = Field(min_length=2, max_length=6)
    description: str = ""
    status: str = "Active"

class TaskIn(BaseModel):
    project_id: int
    title: str = Field(min_length=2)
    status: str = "Todo"
    priority: str = "Medium"
    assignee: str = "Unassigned"
    story_points: int = Field(default=3, ge=1, le=13)
    due_date: str = "2026-12-31"
    epic: str = "General"
    sprint: str = "Sprint 1"

class TaskStatus(BaseModel):
    status: str

class SprintPlanIn(BaseModel):
    capacity_points: int = Field(default=20, ge=1, le=100)
    sprint: str = "Sprint 1"

@app.get("/health")
def health():
    return {"status": "ok", "service": "project-management-ai", "mode": "local-heuristic"}

@app.get("/")
def root():
    return {"message": "Project Management AI — see /docs",
            "endpoints": ["/projects", "/tasks", "/board", "/sprints", "/sprint-plan", "/workload", "/board-ui/"]}

@app.get("/projects")
def list_projects():
    conn = ensure_db()
    return [row_to_dict(r) for r in conn.execute("SELECT * FROM projects")]

@app.post("/projects", status_code=201)
def create_project(p: ProjectIn):
    conn = ensure_db()
    cur = conn.execute("INSERT INTO projects (name, key, description, status) VALUES (?,?,?,?)",
                       (p.name, p.key, p.description, p.status))
    conn.commit()
    return row_to_dict(conn.execute("SELECT * FROM projects WHERE id=?", (cur.lastrowid,)).fetchone())

@app.get("/projects/{project_id}")
def get_project(project_id: int):
    conn = ensure_db()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    if not row:
        return JSONResponse({"error": "project not found"}, status_code=404)
    project = row_to_dict(row)
    project["tasks"] = [row_to_dict(r) for r in conn.execute(
        "SELECT * FROM tasks WHERE project_id=?", (project_id,))]
    return project

def _tasks(conn, where="", args=()):
    return [row_to_dict(r) for r in conn.execute(f"SELECT * FROM tasks {where}", args)]

@app.get("/tasks")
def list_tasks(status: str = "", project_id: int = 0, assignee: str = ""):
    conn = ensure_db()
    if status:
        return _tasks(conn, "WHERE status=?", (status,))
    if project_id:
        return _tasks(conn, "WHERE project_id=?", (project_id,))
    if assignee:
        return _tasks(conn, "WHERE assignee=?", (assignee,))
    return _tasks(conn)

@app.post("/tasks", status_code=201)
def create_task(t: TaskIn):
    conn = ensure_db()
    if not conn.execute("SELECT 1 FROM projects WHERE id=?", (t.project_id,)).fetchone():
        return JSONResponse({"error": "project not found"}, status_code=404)
    cur = conn.execute(
        "INSERT INTO tasks (project_id, title, status, priority, assignee, story_points, due_date, epic, sprint)"
        " VALUES (?,?,?,?,?,?,?,?,?)",
        (t.project_id, t.title, t.status, t.priority, t.assignee, t.story_points, t.due_date, t.epic, t.sprint))
    conn.commit()
    return row_to_dict(conn.execute("SELECT * FROM tasks WHERE id=?", (cur.lastrowid,)).fetchone())

@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    conn = ensure_db()
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return row_to_dict(row) or JSONResponse({"error": "task not found"}, status_code=404)

@app.patch("/tasks/{task_id}")
def move_task(task_id: int, s: TaskStatus):
    if s.status not in ("Todo", "In Progress", "Blocked", "Done"):
        return JSONResponse({"error": "invalid status"}, status_code=400)
    conn = ensure_db()
    conn.execute("UPDATE tasks SET status=? WHERE id=?", (s.status, task_id))
    conn.commit()
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return row_to_dict(row) or JSONResponse({"error": "task not found"}, status_code=404)

@app.get("/board")
def board():
    conn = ensure_db()
    tasks = _tasks(conn)
    return {col: [t for t in tasks if t["status"] == col]
            for col in ("Todo", "In Progress", "Blocked", "Done")}

@app.get("/sprints")
def sprints():
    conn = ensure_db()
    out = []
    for (name,) in conn.execute("SELECT DISTINCT sprint FROM tasks ORDER BY sprint"):
        rows = _tasks(conn, "WHERE sprint=?", (name,))
        out.append({"sprint": name, "total_tasks": len(rows),
                    "done": sum(1 for t in rows if t["status"] == "Done"),
                    "total_points": sum(t["story_points"] for t in rows)})
    return out

@app.post("/sprint-plan")
def sprint_plan(req: SprintPlanIn):
    conn = ensure_db()
    tasks = _tasks(conn, "WHERE sprint=? AND status != 'Done'", (req.sprint,))
    return ai.plan_sprint(tasks, req.capacity_points)

@app.post("/tasks/{task_id}/risk")
def task_risk(task_id: int):
    conn = ensure_db()
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not row:
        return JSONResponse({"error": "task not found"}, status_code=404)
    task = row_to_dict(row)
    active = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE assignee=? AND status IN ('Todo','In Progress','Blocked')",
        (task["assignee"],)).fetchone()[0]
    return ai.risk_score(task, active)

@app.get("/workload")
def workload():
    conn = ensure_db()
    return ai.workload(_tasks(conn))

@app.get("/board-ui/")
def board_ui():
    return FileResponse(os.path.join(os.path.dirname(__file__), "..", "static", "index.html"))
