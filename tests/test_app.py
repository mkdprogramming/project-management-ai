import os
import pytest
from fastapi.testclient import TestClient

@pytest.fixture(autouse=True)
def _db(tmp_path, monkeypatch):
    monkeypatch.setenv("PM_DB", str(tmp_path / "test.db"))

from src.main import app
from src.ai import plan_sprint, risk_score

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_seed_projects_and_tasks():
    projects = client.get("/projects").json()
    assert len(projects) == 2
    assert {p["key"] for p in projects} == {"NET", "ERP"}
    assert len(client.get("/tasks").json()) == 8

def test_board_groups_by_status():
    board = client.get("/board").json()
    assert set(board) == {"Todo", "In Progress", "Blocked", "Done"}
    assert sum(len(v) for v in board.values()) == 8
    assert len(board["Done"]) == 2

def test_create_and_move_task():
    r = client.post("/tasks", json={"project_id": 1, "title": "Test new AP", "priority": "High", "story_points": 3})
    assert r.status_code == 201
    tid = r.json()["id"]
    assert client.patch(f"/tasks/{tid}", json={"status": "In Progress"}).json()["status"] == "In Progress"
    assert client.patch(f"/tasks/{tid}", json={"status": "Nope"}).status_code == 400

def test_sprint_plan_respects_capacity():
    plan = client.post("/sprint-plan", json={"capacity_points": 10, "sprint": "Sprint 1"}).json()
    assert plan["planned_points"] <= 10
    assert plan["utilisation_pct"] <= 100
    assert plan["method"].startswith("local-heuristic")

def test_risk_flags_overdue_critical():
    # Task 2: Critical, due 2026-12-03 (overdue on 2026-12-05) -> High/Critical risk
    risk = client.post("/tasks/2/risk").json()
    assert risk["risk_score"] >= 45
    assert any("Overdue" in x for x in risk["reasons"])

def test_workload_and_sprints():
    w = client.get("/workload").json()
    assert w["load"]["Mehedi Hasan"] == 2  # tasks 1 (In Progress) + 7 (Todo); task 4 is Done
    sprints = client.get("/sprints").json()
    assert {s["sprint"] for s in sprints} == {"Sprint 1", "Sprint 2", "Sprint 3"}

def test_plan_sprint_unit():
    tasks = [{"id": 1, "priority": "Critical", "story_points": 5, "status": "Todo"},
             {"id": 2, "priority": "Low", "story_points": 5, "status": "Todo"}]
    plan = plan_sprint(tasks, 5)
    assert [t["id"] for t in plan["planned"]] == [1]
    assert risk_score({"id": 9, "status": "Done", "priority": "Low", "story_points": 1, "due_date": "2026-12-31"}, 0)["risk_score"] == 0
