# LinkedIn Insights Microservice

A backend service that scrapes LinkedIn company pages, stores the data with proper relational structure (Page, Employees, Posts, Comments), and exposes REST APIs to query and filter this data.

Built for the Deepsolv SDE Intern assignment.

## Tech Stack

- **Framework**: FastAPI (async)
- **Database**: MySQL, accessed via SQLAlchemy 2.0 (async ORM, `aiomysql` driver)
- **Cache**: Redis, TTL based caching on page detail lookups
- **Scraping**: `httpx` + `BeautifulSoup4`
- **Storage**: AWS S3 for mirroring profile/post images, with local disk fallback when no AWS credentials are configured
- **AI Summary**: OpenAI API, with a rule based fallback summary when no API key is configured
- **Containerization**: Docker + docker-compose (API, MySQL, Redis)

## Why scraping falls back to generated data

LinkedIn aggressively blocks anonymous/automated scraping of company pages behind a login wall. The service first attempts a real scrape of the public page HTML. If that fails (which it usually will without a valid authenticated `li_at` session cookie), it falls back to a deterministic mock data generator seeded on the `page_id`, so every run is demoable and repeatable without needing LinkedIn credentials. If you have a valid `li_at` cookie, drop it into `LINKEDIN_LI_AT_COOKIE` in `.env` and the primary scraper will be used instead.

This design (`BaseScraper` interface with `LinkedInHTMLScraper` and `MockDataScraper` implementations, orchestrated by `ScraperService`) means swapping in a different scraping strategy (Selenium, a paid proxy/scraping API, official LinkedIn API access) later only requires implementing `BaseScraper` and doesn't touch any other layer.

## Project Structure

```
linkedin-insights/
├── app/
│   ├── main.py                 FastAPI app, startup, routers
│   ├── config.py                Settings via pydantic-settings
│   ├── database.py              Async engine/session, Base
│   ├── exceptions.py
│   ├── models/                  SQLAlchemy ORM models
│   │   ├── page.py
│   │   ├── employee.py
│   │   ├── post.py
│   │   └── comment.py
│   ├── schemas/                 Pydantic request/response models
│   ├── services/
│   │   ├── scraper.py           Scraping strategies
│   │   ├── cache.py             Redis cache wrapper
│   │   ├── storage.py           S3 / local media mirroring
│   │   └── ai_summary.py        OpenAI powered page summary
│   ├── repositories/
│   │   └── page_repository.py   All DB access for Page/Employee/Post/Comment
│   └── routers/
│       └── pages.py             All /api/v1/pages endpoints
├── static/media/                 Local fallback for mirrored images
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── postman_collection.json
├── .env.example
└── README.md
```

The layering (router → repository → model, with scraping/cache/storage/AI as independent services) keeps each class responsible for exactly one thing, so the API layer never talks to the DB directly and the scraping logic can be swapped without touching routers.

## Database Schema

- **pages**: core page attributes (name, industry, follower_count, head_count, specialities, ai_summary, ...)
- **employees**: `page_id` FK → pages, one row per person scraped as working there
- **posts**: `page_id` FK → pages, up to ~25 most recent posts
- **comments**: `post_id` FK → posts

All relationships are cascade-deleted from the page level.

## Setup

### Option 1: Docker (recommended)

```bash
cp .env.example .env
docker-compose up --build
```

API will be available at `http://localhost:8000`, interactive docs at `http://localhost:8000/docs`.

### Option 2: Local

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# make sure MySQL and Redis are running and .env points to them

uvicorn app.main:app --reload
```

## API Reference

Base path: `/api/v1/pages`

| Method | Path | Description |
|---|---|---|
| GET | `/{page_id}` | Fetch page details. Serves from DB if present, otherwise scrapes in realtime and persists it. Cached in Redis for `CACHE_TTL_SECONDS`. |
| POST | `/{page_id}/refresh` | Force a fresh scrape, replacing existing DB data for that page. |
| GET | `/` | List/search pages. Query params: `name`, `industry`, `min_followers`, `max_followers`, `page`, `size`. |
| GET | `/{page_id}/employees` | Paginated list of people working at the page. |
| GET | `/{page_id}/posts` | Paginated list of recent posts (most recent first). |
| GET | `/{page_id}/posts/{post_id}` | Single post with all its comments. |
| GET | `/{page_id}/posts/{post_id}/comments` | Paginated comments for a post. |
| GET | `/{page_id}/ai-summary` | AI generated (or fallback rule based) summary of the page, cached on the page row after first generation. |
| GET | `/health` | Liveness check. |

All list endpoints return the same pagination envelope:

```json
{
  "total": 42,
  "page": 1,
  "size": 10,
  "pages": 5,
  "items": [ ... ]
}
```

### Example

```bash
curl http://localhost:8000/api/v1/pages/deepsolv
curl "http://localhost:8000/api/v1/pages?min_followers=20000&max_followers=40000"
curl "http://localhost:8000/api/v1/pages/deepsolv/posts?page=1&size=15"
```

## Postman Collection

Import `postman_collection.json` directly into Postman. It uses a `base_url` and `page_id` collection variable, edit those at the top level to point at your running instance.

## Bonus Features Implemented

- **AI Summary** (`app/services/ai_summary.py`): calls OpenAI if `OPENAI_API_KEY` is set, otherwise builds a deterministic rule based summary from stored fields so the endpoint always works.
- **Async everywhere**: DB access via SQLAlchemy async engine, scraping via `httpx.AsyncClient`, cache via `redis.asyncio`.
- **S3 storage**: `app/services/storage.py` mirrors profile pictures and post images into S3 when AWS credentials are set, otherwise saves to `static/media` and serves them from the API itself.
- **Redis caching**: page detail responses are cached with a configurable TTL (`CACHE_TTL_SECONDS`, defaults to 300s) and invalidated on refresh.
- **Docker**: `Dockerfile` + `docker-compose.yml` bring up the API, MySQL and Redis together.

## Notes / Assumptions

- `head_count` is stored as the LinkedIn style range string (e.g. `51-200`) rather than a single number, matching what LinkedIn itself displays.
- `specialities` is stored as a JSON array column.
- Posts are capped at ~25 per page and sorted by `posted_at` descending on read.
- Since real LinkedIn scraping requires an authenticated session, the mock generator is seeded deterministically per `page_id` so re-running scrapes for the same page id before it exists in the DB is repeatable.
