from fastapi import FastAPI, UploadFile, File
from pathlib import Path
import shutil

app = FastAPI(
    title="LLM Document Intelligence API",
    version="1.0.0"
)

# Folder where uploaded documents will be stored
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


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


@app.post("/api/documents/upload")
async def upload_document(file: UploadFile = File(...)):

    file_path = UPLOAD_DIR / file.filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {
        "message": "Document uploaded successfully",
        "filename": file.filename,
        "content_type": file.content_type,
        "path": str(file_path)
    }