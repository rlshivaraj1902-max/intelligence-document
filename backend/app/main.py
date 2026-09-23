from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.chat import router as chat_router
from app.api.auth import router as auth_router
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router
from app.api.export import router as export_router

from app import chunk_models, conversation_models, models, user_models
from app.database import Base, engine, ensure_auth_schema


Base.metadata.create_all(bind=engine)
ensure_auth_schema()


app = FastAPI(
    title="LLM Document Intelligence API",
    version="1.0.0",
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "message": "LLM Document Intelligence API is running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy"
    }


app.include_router(
    auth_router,
    prefix="/api/auth",
    tags=["Authentication"],
)

app.include_router(
    documents_router,
    prefix="/api/documents",
    tags=["Documents"],
)

app.include_router(
    chat_router,
    prefix="/api/chat",
    tags=["Chat"],
)

app.include_router(
    export_router,
    prefix="/api/export",
    tags=["Export"],
)