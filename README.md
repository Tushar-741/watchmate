# WatchMate

**Backend REST API for movie watchlists, streaming platforms, ratings and user reviews.**

WatchMate lets clients browse movies and platforms, register and sign in, and rate movies. Django REST Framework (DRF) handles request validation and JSON serialization; Django ORM performs database queries.

[![API tests](https://github.com/Tushar-741/watchmate/actions/workflows/tests.yml/badge.svg)](https://github.com/Tushar-741/watchmate/actions/workflows/tests.yml)

## Features

- Token authentication: registration, login and logout.
- Role-based permissions: anyone can browse; staff manage watchlists and platforms; reviewers can modify only their own reviews.
- Rating validation from 1–5, one review per user per watchlist, accurate review count and average.
- Search by movie/platform name, filter by platform or active status, order and paginate watchlists.
- Automated API tests, SQLite for local development, environment-based PostgreSQL support and a Docker build.

## Architecture

```text
Client (browser / curl / Postman)
            |
       HTTP + JSON
            |
    Django REST API
            |
   Authentication + permissions
            |
      Django ORM
            |
    SQLite / PostgreSQL
```

`StreamPlatform 1 → many Watchlist 1 → many Review`; each review belongs to one Django user.

## Run locally

Prerequisites: **Python 3.12** (Django 6.0), Git and pip.

```bash
git clone https://github.com/Tushar-741/watchmate.git
cd watchmate
python -m venv .venv
```

Activate the virtual environment:

- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open [API list](http://127.0.0.1:8000/watch/list2/) or [admin](http://127.0.0.1:8000/admin/). A fresh database starts empty; use the Django admin or API to create data. Do not commit local database files or tokens.

## API reference

| Endpoint | Methods | Permission |
|---|---|---|
| `/health/` | GET | Public |
| `/account/register/` | POST | Public |
| `/account/login/` | POST | Public |
| `/account/logout/` | POST | Authenticated |
| `/watch/stream/` | GET, POST | Read public; write staff |
| `/watch/stream/{id}/` | GET, PUT, PATCH, DELETE | Read public; write staff |
| `/watch/list/` | GET, POST | Read public; write staff |
| `/watch/list2/` | GET, POST | Read public; write staff |
| `/watch/{id}/` | GET, PUT, PATCH, DELETE | Read public; write staff |
| `/watch/{id}/reviews/` | GET | Public |
| `/watch/{id}/review-create/` | POST | Authenticated |
| `/watch/review/{id}/` | GET, PUT, PATCH, DELETE | Read public; write review owner |
| `/watch/reviews/?username=name` | GET | Public |

### Example requests

Register a new account:

```bash
curl -X POST http://localhost:8000/account/register/ \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","password":"replace-with-a-strong-password","password2":"replace-with-a-strong-password"}'
```

Login with username and password; registration or login returns a token. Replace `YOUR_TOKEN` below with that token.

Create a platform using a staff user's token:

```bash
curl -X POST http://localhost:8000/watch/stream/ \
  -H "Authorization: Token YOUR_TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Example Streaming","about":"Demo platform","website":"https://example.com"}'
```

Create a watchlist entry using the returned platform ID (staff token only):

```bash
curl -X POST http://localhost:8000/watch/list/ \
  -H "Authorization: Token YOUR_TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"Example Movie","storyline":"A demo movie","platform_id":1,"active":true}'
```

List filtered results:

```bash
curl "http://localhost:8000/watch/list2/?search=example&active=true&ordering=-avg_rating&limit=5&start=0"
```

Post a review for the movie ID returned by creation:

```bash
curl -X POST http://localhost:8000/watch/1/review-create/ \
  -H "Authorization: Token YOUR_TOKEN" -H "Content-Type: application/json" \
  -d '{"rating":5,"description":"Great movie"}'
```

Review creation and detail routes are rate limited. HTTP status codes include 200, 201, 204, 400, 401, 403, 404 and 429.

## Tests

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Tests cover registration/login/logout, validation, public and admin permissions, review ownership, ratings, search/filter/order/pagination. GitHub Actions runs these on pushes and pull requests.

## PostgreSQL and Docker

To run a local PostgreSQL + API stack with Docker Compose (not a public deployment), generate a strong password and set `POSTGRES_PASSWORD`.

Windows PowerShell: `$env:POSTGRES_PASSWORD = "replace-with-your-own-password"`

macOS/Linux: `export POSTGRES_PASSWORD="replace-with-your-own-password"`

```bash
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
docker compose logs web
```

The API is bound to localhost. Run `docker compose down` to stop; the named volume persists. Do not use `down -v` unless you intentionally want to delete the database.

## Hosting checklist

The Dockerfile provides a Gunicorn container. The development server and local Compose settings are not for internet-facing production. Choose a separate hosting provider with PostgreSQL and HTTPS. Before deployment, supply these environment variables (do not commit secret values):

| Variable | Production value |
|---|---|
| `DJANGO_DEBUG` | `false` |
| `DJANGO_SECRET_KEY` | Long random key, stored in hosting secrets |
| `DJANGO_ALLOWED_HOSTS` | Actual hostname, comma-separated |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Full HTTPS origin(s) |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | Hosting database connection details |
| `POSTGRES_SSLMODE` | `require` where provider requires TLS |
| `DJANGO_TRUST_PROXY` | `true` only when the HTTPS proxy overwrites X-Forwarded-Proto |

Run `python manage.py migrate --noinput` as a release command. The Docker build collects static assets, served with WhiteNoise. Set the health-check route to `/health/`, require HTTPS, and review logs and database backups. Run `python manage.py check --deploy` to identify any remaining deployment-specific hardening questions.

A hosted instance still requires the hosting account, database, domain/HTTPS configuration and verification. No public API URL is claimed here until deployment is confirmed.

## Author

**Tushar Sharma** — B.Tech AI & ML (2027), focused on Python backend engineering.

- [GitHub](https://github.com/Tushar-741)
- [Portfolio](https://papaya-daffodil-f65183.netlify.app/)
