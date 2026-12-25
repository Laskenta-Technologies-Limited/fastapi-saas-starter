# FastAPI SaaS Starter

![tests](https://github.com/Laskenta-Technologies-Limited/fastapi-saas-starter/actions/workflows/ci.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688)
![docker](https://img.shields.io/badge/docker-compose-2496ED)

A clean, tested backend you can start a real SaaS product on today. Authentication, users, plans, a sample resource with ownership rules, an admin area, Docker and PostgreSQL support are already done, so you can go straight to the features your customers pay for.

Built by [Laskenta Technologies Limited](https://laskentatech.pro), from the setup we use for client projects.

## What is included

* **Auth:** register, login, JWT access and refresh tokens, profile update
* **Secure passwords:** PBKDF2 SHA256 with 390,000 iterations from the Python standard library (no native build issues on Windows)
* **Plans and limits:** free, pro and business plans with per plan quotas (returns `402 Payment Required` when exceeded)
* **Projects resource:** full CRUD with pagination, search, status filter and strict ownership checks
* **Admin API:** platform stats, list users, change plan, disable or promote users
* **First user becomes admin** automatically, or set `FIRST_ADMIN_EMAIL`
* **Request IDs and timing headers** on every response for easy debugging
* **SQLite for development, PostgreSQL for production** with one environment variable
* **Docker and docker compose**
* **10 API tests** running on an in memory database, plus CI with GitHub Actions

## Quick start

```bash
git clone https://github.com/Laskenta-Technologies-Limited/fastapi-saas-starter.git
cd fastapi-saas-starter
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS or Linux
pip install -r requirements.txt
copy .env.example .env          # use cp on macOS or Linux
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for interactive documentation.

## With Docker and PostgreSQL

```bash
docker compose up --build
```

## API overview

| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | create an account |
| POST | `/auth/login` | get access and refresh tokens |
| POST | `/auth/refresh` | swap a refresh token for new tokens |
| GET, PATCH | `/auth/me` | read or update your profile |
| GET, POST | `/projects` | list (paginated) or create projects |
| GET, PATCH, DELETE | `/projects/{id}` | manage one project |
| GET | `/admin/stats` | users, projects and plan breakdown |
| GET | `/admin/users` | list users |
| PATCH | `/admin/users/{id}` | change plan, disable, promote |
| GET | `/health` | health check for load balancers |

## Project structure

```
app/
  main.py          app factory, middleware, routers
  config.py        settings from environment or .env
  database.py      SQLAlchemy 2.0 engine and session
  models.py        User and Project tables
  schemas.py       request and response models
  security.py      password hashing and JWT
  deps.py          current user, admin guard, plan limits
  routers/         auth, projects, admin
tests/             API tests
```

## Adding your own resource

1. Add a model in `app/models.py`
2. Add schemas in `app/schemas.py`
3. Copy `app/routers/projects.py`, rename it and register it in `app/main.py`
4. Write tests by copying `tests/test_api.py`

## Going to production

* Set a long random `SECRET_KEY` (`python -c "import secrets; print(secrets.token_urlsafe(64))"`)
* Use PostgreSQL and add Alembic for migrations
* Restrict `CORS_ORIGINS` to your real frontend domains
* Put the API behind HTTPS (Nginx, Caddy or Cloudflare)

## Tests

```bash
pip install pytest
pytest -q
```

## Need help building your product?

Laskenta Technologies builds web apps, mobile apps and AI agent systems for startups and businesses. Reach us at support@laskentatech.pro.

## License

MIT, Copyright 2026 Laskenta Technologies Limited. If this starter saves you a week, please give it a star.
