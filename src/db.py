"""SQLite storage for project-management-ai. DB path is read per call
from the PM_DB env var (never at import), so tests can use a temp DB."""
import os, sqlite3

def db_path():
    return os.getenv("PM_DB", os.path.join(os.path.dirname(__file__), "..", "data", "pm.db"))

def connect():
    path = db_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

SEED_PROJECTS = [
    (1, "Network Upgrade", "NET", "Core network upgrade for 120+ users: switches, firewall, Wi-Fi", "Active"),
    (2, "ERP Rollout", "ERP", "Roll out ERP across AIT, Banglalink and Carga teams", "Active"),
]
SEED_TASKS = [
    # id, project_id, title, status, priority, assignee, points, due, epic, sprint
    (1, 1, "Replace core switch (head office)", "In Progress", "High", "Mehedi Hasan", 8, "2026-12-10", "Infrastructure", "Sprint 1"),
    (2, 1, "Migrate firewall rules to new device", "Todo", "Critical", "Muktadir Rahman", 5, "2026-12-03", "Security", "Sprint 1"),
    (3, 1, "Upgrade Wi-Fi access points, floor 2", "Todo", "Medium", "Shahriar Ahmed", 3, "2026-12-18", "Infrastructure", "Sprint 2"),
    (4, 1, "Document network topology", "Done", "Low", "Mehedi Hasan", 2, "2026-11-28", "Documentation", "Sprint 1"),
    (5, 2, "Collect requirements from finance team", "Done", "High", "Muktadir Rahman", 3, "2026-11-30", "Discovery", "Sprint 1"),
    (6, 2, "Configure ERP user roles & permissions", "In Progress", "High", "Shahriar Ahmed", 5, "2026-12-12", "Access Control", "Sprint 2"),
    (7, 2, "Migrate asset data (513 units) to ERP", "Todo", "Critical", "Mehedi Hasan", 8, "2026-12-04", "Data Migration", "Sprint 2"),
    (8, 2, "Train 120 users on ERP basics", "Todo", "Medium", "Muktadir Rahman", 5, "2026-12-22", "Training", "Sprint 3"),
]

def ensure_db():
    conn = connect()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS projects
            (id INTEGER PRIMARY KEY, name TEXT, key TEXT, description TEXT, status TEXT);
        CREATE TABLE IF NOT EXISTS tasks
            (id INTEGER PRIMARY KEY, project_id INTEGER, title TEXT, status TEXT,
             priority TEXT, assignee TEXT, story_points INTEGER, due_date TEXT,
             epic TEXT, sprint TEXT);
    """)
    if conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0:
        conn.executemany("INSERT INTO projects VALUES (?,?,?,?,?)", SEED_PROJECTS)
        conn.executemany("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?)", SEED_TASKS)
    conn.commit()
    return conn

def row_to_dict(r):
    return dict(r) if r else None
