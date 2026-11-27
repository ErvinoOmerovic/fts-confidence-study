from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.database import (
    DatabaseSchemaError,
    DatabaseUnavailableError,
    connect_to_result_database,
)
from .config import get_database_path
from .routes import router
from .run_manager import run_manager
from src.evaluation.posthoc_judge import posthoc_judge_manager


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Ensure a fresh installation has a usable results database."""
    database_path = get_database_path()
    connection, _cursor = connect_to_result_database(database_path)
    connection.close()
    app.state.posthoc_judge_manager.recover(database_path)
    app.state.run_manager.recover(database_path)
    yield


app = FastAPI(lifespan=lifespan)
app.state.run_manager = run_manager
app.state.posthoc_judge_manager = posthoc_judge_manager


@app.exception_handler(DatabaseUnavailableError)
def database_unavailable_handler(_, exc: DatabaseUnavailableError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(DatabaseSchemaError)
def database_schema_handler(_, exc: DatabaseSchemaError) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
    ],
    allow_methods=["DELETE", "GET", "OPTIONS", "PATCH", "POST"],
    allow_headers=["*"],
)

app.include_router(router)
