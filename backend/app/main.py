from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.api.routes.auth import router as auth_router
from backend.app.api.routes.knowledge import router as knowledge_router
from backend.app.api.routes.organizations import router as organizations_router
from backend.app.api.routes.tickets import router as ticket_router
from backend.app.database.init_db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        init_db()
    except Exception as exc:
        print(f"Startup DB migration check skipped/failed: {exc}")
    yield


app = FastAPI(
    title="AI Support Triage Copilot",
    description="AI-powered personal & organization support triage platform",
    version="2.0.0",
    lifespan=lifespan,
)


app.include_router(auth_router)
app.include_router(ticket_router)
app.include_router(knowledge_router)
app.include_router(organizations_router)


@app.get("/")
def home():
    return {
        "message": "Support Triage Copilot API"
    }


@app.get("/health")
def health():
    return {
        "status": "running"
    }
