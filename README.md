# LinkedIn Insights Microservice

Backend service for the Deepsolv SDE Intern assignment. Takes a LinkedIn company page id, scrapes/stores its data, and serves it back through a REST API with filtering, pagination, and a few extras (AI summary, caching, S3 mirroring).

## Stack

- FastAPI, fully async
- MySQL via SQLAlchemy 2.0 (async, aiomysql driver)
- Redis for caching page lookups
- httpx + BeautifulSoup for scraping
- OpenAI for the AI summary bonus (optional, falls back if no key)
- S3 for mirroring images (optional, falls back to local disk)
- Docker + docker-compose for running the whole thing together

## About the scraper

LinkedIn locks company pages behind a login wall pretty aggressively, so scraping it anonymously doesn't reliably work — it needs an authenticated `li_at` cookie to get anything real back. I built it so the scraper tries a real HTML scrape first, and if that fails it falls back to a mock data generator that's seeded off the `page_id`, so the same page always generates the same data and the whole thing stays demoable without needing LinkedIn credentials on hand.

If you do have a valid `li_at` cookie, put it in `.env` as `LINKEDIN_LI_AT_COOKIE` and it'll try the real scrape.

Scraper logic lives behind a `BaseScraper` interface (`LinkedInHTMLScraper` + `MockDataScraper`), so if I wanted to swap in something like Selenium or a paid scraping API later, that's the only place I'd touch.

## Structure

```
app/
├── main.py              app setup, startup hook, router registration
├── config.py            env-based settings
├── database.py          async engine/session
├── exceptions.py
├── models/              SQLAlchemy models: page, employee, post, comment
├── schemas/             pydantic in/out models
├── services/
│   ├── scraper.py       scraping + fallback
│   ├── cache.py         redis wrapper
│   ├── storage.py       s3 / local media
│   └── ai_summary.py    openai + fallback summary
├── repositories/
│   └── page_repository.py
└── routers/
    └── pages.py
static/media/            local fallback for images
```

Router → repository → model, with scraping/caching/storage/AI kept as separate services. Mainly so the API layer isn't touching the DB directly and I can swap scraping strategy without touching routes.

## DB schema

- `pages` — name, industry, follower_count, head_count, specialities, ai_summary, etc.
- `employees` — FK to pages, one row per person scraped off the page
- `posts` — FK to pages, up to ~25 most recent
- `comments` — FK to posts

Cascades down from page on delete.

## Running it

**Docker:**
```bash
cp .env.example .env
docker-compose up --build
```
Runs at `localhost:8000`, docs at `/docs`.

**Locally:**
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # point at your own mysql/redis
uvicorn app.main:app --reload
```

## API

Base: `/api/v1/pages`

| Method | Path | What it does |
|---|---|---|
| GET | `/{page_id}` | Get page — serves from DB if it exists, otherwise scrapes and stores it. Cached in Redis. |
| POST | `/{page_id}/refresh` | Force a re-scrape, overwrites what's stored. |
| GET | `/` | List/search — filter by `name`, `industry`, `min_followers`, `max_followers`. |
| GET | `/{page_id}/employees` | Paginated. |
| GET | `/{page_id}/posts` | Paginated, newest first. |
| GET | `/{page_id}/posts/{post_id}` | Single post + comments. |
| GET | `/{page_id}/posts/{post_id}/comments` | Paginated. |
| GET | `/{page_id}/ai-summary` | AI-generated (or rule-based fallback) summary, cached after first run. |
| GET | `/health` | — |

Paginated responses look like:
```json
{ "total": 42, "page": 1, "size": 10, "pages": 5, "items": [...] }
```

```bash
curl http://localhost:8000/api/v1/pages/deepsolv
curl "http://localhost:8000/api/v1/pages?min_followers=20000&max_followers=40000"
curl "http://localhost:8000/api/v1/pages/deepsolv/posts?page=1&size=15"
```

Postman collection is in `postman_collection.json` — just set `base_url` and `page_id` variables after importing.

## Bonus stuff done

- AI summary via OpenAI, rule-based fallback if no key set
- Everything async (db, scraping, cache)
- S3 image mirroring, local disk if no AWS creds
- Redis caching w/ TTL, invalidated on refresh
- Dockerized (api + mysql + redis)

## A few notes

- `head_count` is stored as a range string (`51-200`) like LinkedIn shows it, not a single number
- `specialities` is a JSON array column
- Posts capped around 25, sorted newest-first on read
- Mock generator is seeded per `page_id` so it's repeatable across runs — real scraping needs an authenticated session which I didn't want to depend on for a demo