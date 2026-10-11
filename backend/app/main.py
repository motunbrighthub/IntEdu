from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import ai, auth, classes, health, interventions, meta, students
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="N-ATLAS Education Intelligence API",
    version="0.1.0",
    description=(
        "Multilingual education intelligence for Nigerian secondary schools. "
        "Risk indicators are educational support signals, not predictions of a student's future."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

for r in (health.router, auth.router, meta.router, classes.router, students.router, ai.router, interventions.router):
    app.include_router(r)


@app.exception_handler(Exception)
async def unhandled_error(_: Request, __: Exception) -> JSONResponse:
    # Never leak stack traces or internals to clients.
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
