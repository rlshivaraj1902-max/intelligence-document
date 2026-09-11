from fastapi import FastAPI

app = FastAPI(
    title="LLM Document Intelligence API",
    version="1.0.0"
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