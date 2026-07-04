from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import init_db
from app.routers import pages

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Backend service to scrape, store and query insights of LinkedIn company pages.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(pages.router)


@app.on_event("startup")
async def on_startup():
    await init_db()


@app.get("/")
async def root():
    return {"service": settings.app_name, "status": "running", "docs": "/docs"}


@app.get("/health")
async def health_check():
    return {"status": "ok"}
