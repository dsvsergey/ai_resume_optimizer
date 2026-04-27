from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    auth,
    billing,
    export,
    job,
    logs,
    optimize,
    rag,
    resume,
    tasks,
    tests,
)
from app.core.config import settings
from app.core.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables if not exists (dev convenience, Alembic handles prod)
    from app.models.user import Base
    from app.models.resume import Resume
    from app.models.job import Job
    from app.models.result import Result
    from app.models.subscription import Subscription

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(
    title="AI Resume Optimizer API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(resume.router, prefix="/api/v1")
app.include_router(job.router, prefix="/api/v1")
app.include_router(optimize.router, prefix="/api/v1")
app.include_router(tasks.router, prefix="/api/v1")
app.include_router(export.router, prefix="/api/v1")
app.include_router(billing.router, prefix="/api/v1")
app.include_router(rag.router, prefix="/api/v1")
app.include_router(tests.router, prefix="/api/v1")
app.include_router(logs.router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}
