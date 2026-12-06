"""Local-heuristic AI for project management: sprint planning, risk, workload.

No model calls, no API key needed. Rules are transparent and labelled as
heuristics in every response. Set OPENAI_API_KEY to plug a real LLM in later.
"""
from datetime import date

PRIORITY_WEIGHT = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}

def plan_sprint(tasks, capacity_points):
    """Pick tasks for a sprint: highest priority first, within capacity.

    Returns dict with planned / left_out lists and utilisation %.
    """
    ranked = sorted(tasks, key=lambda t: (-PRIORITY_WEIGHT.get(t["priority"], 1), t["story_points"]))
    planned, left_out, used = [], [], 0
    for t in ranked:
        if t["status"] == "Done":
            continue
        if used + t["story_points"] <= capacity_points:
            planned.append(t)
            used += t["story_points"]
        else:
            left_out.append(t)
    util = round(100 * used / capacity_points, 1) if capacity_points else 0.0
    return {"planned": planned, "left_out": left_out,
            "capacity_points": capacity_points, "planned_points": used,
            "utilisation_pct": util, "method": "local-heuristic: priority-weighted greedy fill"}

def risk_score(task, assignee_active_count):
    """Score 0-100 that a task will slip, with human-readable reasons."""
    score, reasons = 0, []
    if task["status"] == "Done":
        return {"task_id": task["id"], "risk_score": 0, "level": "Low",
                "reasons": ["Task is done"], "method": "local-heuristic"}
    if task["status"] == "Blocked":
        score += 40; reasons.append("Task is blocked")
    try:
        due = date.fromisoformat(task["due_date"])
        days_left = (due - date.today()).days
        if days_left < 0:
            score += 35; reasons.append(f"Overdue by {-days_left} day(s)")
        elif days_left <= 2:
            score += 20; reasons.append(f"Due in {days_left} day(s)")
    except (ValueError, TypeError):
        reasons.append("No valid due date")
    if assignee_active_count >= 5:
        score += 25; reasons.append(f"Assignee has {assignee_active_count} active tasks (overloaded)")
    elif assignee_active_count >= 3:
        score += 10; reasons.append(f"Assignee has {assignee_active_count} active tasks")
    if task["priority"] == "Critical":
        score += 15; reasons.append("Critical priority")
    if task["story_points"] >= 8:
        score += 10; reasons.append("Large task (8+ story points)")
    score = min(score, 100)
    level = "Critical" if score >= 70 else "High" if score >= 45 else "Medium" if score >= 20 else "Low"
    return {"task_id": task["id"], "risk_score": score, "level": level,
            "reasons": reasons or ["No risk signals"], "method": "local-heuristic"}

def workload(tasks):
    """Per-assignee load + rebalance suggestions (overloaded -> least loaded)."""
    active = [t for t in tasks if t["status"] in ("Todo", "In Progress", "Blocked")]
    load = {}
    for t in active:
        load.setdefault(t["assignee"], []).append(t)
    least_loaded = min(load, key=lambda k: len(load[k])) if load else None
    suggestions = []
    for person, mine in load.items():
        if len(mine) >= 5 and least_loaded and least_loaded != person:
            movable = sorted(mine, key=lambda t: PRIORITY_WEIGHT.get(t["priority"], 1))[0]
            suggestions.append(
                f"Move '{movable['title']}' (task {movable['id']}) from {person} "
                f"({len(mine)} active) to {least_loaded} ({len(load[least_loaded])} active)")
    return {"load": {k: len(v) for k, v in load.items()},
            "overloaded": [k for k, v in load.items() if len(v) >= 5],
            "suggestions": suggestions, "method": "local-heuristic"}
