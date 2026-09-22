import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY"
)

if not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing from .env"
    )


client = genai.Client(
    api_key=GEMINI_API_KEY
)


IMAGE_PATH = Path(
    "uploads/test_image.png"
)


VISION_MODEL = "gemini-3.8-flash"


PROMPT = """
Analyze this image for a document intelligence system.

Explain:

1. What the image represents.
2. Important objects or components.
3. Important visible text.
4. Relationships between components.
5. Any chart, graph or diagram information.
6. Important numbers or values.
7. Any uncertainty.

Do not invent information that is not visible.
Return a factual description suitable for semantic search.
"""


def main():

    print()
    print(
        "========================================"
    )
    print(
        "GEMINI VISION TEST"
    )
    print(
        "========================================"
    )

    if not IMAGE_PATH.exists():
        print(
            f"Image not found: {IMAGE_PATH}"
        )
        print()
        print(
            "Put an image at this location or "
            "change IMAGE_PATH."
        )
        return

    image_bytes = (
        IMAGE_PATH.read_bytes()
    )

    response = client.models.generate_content(
        model=VISION_MODEL,
        contents=[
            types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/png",
            ),
            PROMPT,
        ],
    )

    print()
    print(
        "Gemini response:"
    )
    print(
        "----------------------------------------"
    )
    print(
        response.text
    )

    print(
        "========================================"
    )


if __name__ == "__main__":
    main()