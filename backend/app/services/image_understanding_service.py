from pathlib import Path

from google.genai import types

from app.services.embedding_service import get_gemini_client


VISION_MODEL = "gemini-2.5-flash"

IMAGE_ANALYSIS_PROMPT = """
You are analyzing an image extracted from a technical document.

Create a detailed but factual description for semantic search and retrieval.
Identify what the image represents, its visual type, visible labels and text,
important components and relationships, arrows or process flow, clearly visible
numbers and measurements, chart trends, and important technical information.
State uncertainty when text cannot be read. Do not invent information.
Return a structured plain-text description suitable for embedding.
""".strip()


def get_mime_type(image_path: Path) -> str:
    """Return the MIME type supported by Gemini for an image extension."""

    mime_types = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
        ".gif": "image/gif",
    }
    return mime_types.get(image_path.suffix.lower(), "application/octet-stream")


def analyze_image(image_path: Path) -> str:
    """Analyze one extracted image using Gemini's multimodal model."""

    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    response = get_gemini_client().models.generate_content(
        model=VISION_MODEL,
        contents=[
            types.Part.from_bytes(
                data=image_path.read_bytes(),
                mime_type=get_mime_type(image_path),
            ),
            IMAGE_ANALYSIS_PROMPT,
        ],
    )

    description = response.text
    if not description or not description.strip():
        raise RuntimeError("Gemini returned an empty image description.")
    return description.strip()


def build_image_embedding_text(
    *,
    filename: str,
    page_number: int,
    description: str,
) -> str:
    """Combine image metadata and its description into searchable text."""

    return (
        f"Document visual on page {page_number}.\n\n"
        f"Image: {filename}\n\n"
        f"Visual description:\n{description}"
    ).strip()