# Project Management AI 🗂️

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![CI](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=flat-square&logo=githubactions&logoColor=white)

A Jira-like project manager with **AI sprint planning, risk prediction and workload balancing** — built the way I actually run IT projects at Astha IT: projects → epics → tasks → sprints → Kanban board, with a clear answer to *"will this sprint slip?"*

> AI here is a **transparent local heuristic** (priority-weighted planning, overdue / blocked / overload signals). No API key, no cloud bill. Set `OPENAI_API_KEY` in `.env` to plug a real LLM in later.

## Features

- **Projects & tasks** — create projects, add tasks with priority, story points, epic, sprint, assignee and due date
- **Kanban board** — `GET /board` groups tasks into Todo / In Progress / Blocked / Done; live HTML board at `/board-ui/`
- **AI sprint planner** — `POST /sprint-plan` fills a sprint greedily by priority within your capacity (story points) and reports utilisation
- **AI risk predictor** — `POST /tasks/{id}/risk` scores 0–100 with reasons: overdue, blocked, overloaded assignee, critical priority, large task
- **Workload balancer** — `GET /workload` shows active tasks per person and suggests moving a task from an overloaded member to the least-loaded one
- **Sprint overview** — `GET /sprints` with done-count and total points per sprint

## Architecture

```
Client / Kanban UI ──► FastAPI (src/main.py) ──► SQLite (data/pm.db)
                              │
                              ├─ src/ai.py   — sprint plan / risk / workload (local heuristic)
                              └─ src/db.py   — schema + seed data (2 projects, 8 tasks)
```

## Tech Stack

| Layer | Choice |
|---|---|
| API | Python 3.12, FastAPI, Pydantic |
| Data | SQLite (file `data/pm.db`, `PM_DB` env override) |
| AI | Local heuristic rules (see `src/ai.py`) |
| DevOps | Dockerfile, docker-compose, GitHub Actions CI, pytest |

## Quickstart

```bash
git clone https://github.com/mkdprogramming/project-management-ai.git
cd project-management-ai
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
# Docs: http://localhost:8000/docs  •  Kanban: http://localhost:8000/board-ui/
```

## Docker

```bash
docker compose up --build
# http://localhost:8000/docs
```

## API Endpoints

| Method | Endpoint | What it does |
|---|---|---|
| GET | `/health` | Health check |
| GET / POST | `/projects` | List / create projects |
| GET | `/projects/{id}` | Project + its tasks |
| GET / POST | `/tasks` | List (filter `?status=&project_id=&assignee=`) / create |
| GET / PATCH | `/tasks/{id}` | Get / move status (Todo, In Progress, Blocked, Done) |
| GET | `/board` | Kanban board grouped by status |
| GET | `/sprints` | Sprint summary (tasks, done, points) |
| POST | `/sprint-plan` | AI sprint plan `{capacity_points, sprint}` |
| POST | `/tasks/{id}/risk` | AI slip-risk score + reasons |
| GET | `/workload` | Load per assignee + rebalance suggestions |
| GET | `/board-ui/` | Live Kanban HTML page |

### Example

```bash
curl -X POST localhost:8000/sprint-plan -H 'Content-Type: application/json' \
  -d '{"capacity_points": 13, "sprint": "Sprint 2"}'
curl -X POST localhost:8000/tasks/2/risk
```

## Seed Data

- **NET — Network Upgrade**: replace core switch, migrate firewall rules, Wi-Fi upgrade, topology docs
- **ERP — ERP Rollout**: requirements, roles & permissions, migrate 513 asset units, train 120 users

## Project Structure

```
project-management-ai/
├── src/
│   ├── main.py      # FastAPI app, all endpoints
│   ├── ai.py        # sprint planner, risk scorer, workload balancer
│   └── db.py        # SQLite schema + seed data
├── static/index.html # Kanban board UI
├── tests/test_app.py
├── Dockerfile  docker-compose.yml  .github/workflows/ci.yml
└── README.md
```

## Roadmap

- [ ] Drag-and-drop Kanban + auth
- [ ] Burndown chart per sprint
- [ ] Real LLM risk summaries (optional `OPENAI_API_KEY`)
- [ ] Postgres + Alembic migrations

## License

MIT — see [LICENSE](LICENSE).

---

Built by Md Muktadir Rahman — AI Software Engineer | DevOps
