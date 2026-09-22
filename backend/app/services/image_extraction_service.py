from pathlib import Path
from typing import Any

import pymupdf


MIN_IMAGE_WIDTH = 100
MIN_IMAGE_HEIGHT = 100
MIN_IMAGE_AREA = 10_000


def get_image_output_directory(pdf_path: Path) -> Path:
    """Create the dedicated image directory for a PDF."""

    image_directory = pdf_path.parent / "images" / pdf_path.stem
    image_directory.mkdir(parents=True, exist_ok=True)
    return image_directory


def is_useful_image(width: int, height: int) -> bool:
    """Reject very small embedded images such as decorative icons."""

    return (
        width >= MIN_IMAGE_WIDTH
        and height >= MIN_IMAGE_HEIGHT
        and width * height >= MIN_IMAGE_AREA
    )


def extract_pdf_images(file_path: Path) -> list[dict[str, Any]]:
    """Extract useful embedded images from every PDF page."""

    if not file_path.exists():
        raise FileNotFoundError(f"PDF file not found: {file_path}")
    if file_path.suffix.lower() != ".pdf":
        raise ValueError("Image extraction currently supports PDF files only.")

    output_directory = get_image_output_directory(file_path)
    document = pymupdf.open(file_path)
    extracted_images: list[dict[str, Any]] = []

    try:
        for page_number, page in enumerate(document, start=1):
            saved_image_number = 0

            for image_index, image_info in enumerate(
                page.get_images(full=True),
                start=1,
            ):
                xref = image_info[0]

                try:
                    image_data = document.extract_image(xref)
                except Exception:
                    continue

                width = int(image_data.get("width", 0))
                height = int(image_data.get("height", 0))
                if not is_useful_image(width, height):
                    continue

                image_bytes = image_data.get("image")
                if not image_bytes:
                    continue

                image_extension = image_data.get("ext", "png")
                saved_image_number += 1
                filename = (
                    f"page_{page_number}_image_{saved_image_number}."
                    f"{image_extension}"
                )
                output_path = output_directory / filename
                output_path.write_bytes(image_bytes)

                extracted_images.append(
                    {
                        "page_number": page_number,
                        "image_number": saved_image_number,
                        "image_type": "embedded_image",
                        "filename": filename,
                        "file_path": str(output_path),
                        "width": width,
                        "height": height,
                        "image_format": image_extension,
                        "xref": xref,
                        "source_image_index": image_index,
                    }
                )
    finally:
        document.close()

    return extracted_images


def render_pdf_pages_as_images(
    file_path: Path,
    output_directory: Path | None = None,
    dpi: int = 150,
) -> list[dict[str, Any]]:
    """Render complete PDF pages for visuals without embedded images."""

    if not file_path.exists():
        raise FileNotFoundError(f"PDF file not found: {file_path}")
    if dpi <= 0:
        raise ValueError("DPI must be greater than zero.")

    if output_directory is None:
        output_directory = file_path.parent / "page_images" / file_path.stem
    output_directory.mkdir(parents=True, exist_ok=True)

    document = pymupdf.open(file_path)
    rendered_pages: list[dict[str, Any]] = []

    try:
        matrix = pymupdf.Matrix(dpi / 72, dpi / 72)
        for page_number, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            filename = f"page_{page_number}.png"
            output_path = output_directory / filename
            pixmap.save(str(output_path))
            rendered_pages.append(
                {
                    "page_number": page_number,
                    "image_number": 1,
                    "image_type": "page_render",
                    "filename": filename,
                    "file_path": str(output_path),
                    "width": pixmap.width,
                    "height": pixmap.height,
                    "image_format": "png",
                }
            )
    finally:
        document.close()

    return rendered_pages


def get_image_summary(images: list[dict[str, Any]]) -> dict[str, int]:
    """Return basic extraction statistics."""

    return {
        "total_images": len(images),
        "embedded_images": sum(
            image.get("image_type") == "embedded_image" for image in images
        ),
        "page_renders": sum(
            image.get("image_type") == "page_render" for image in images
        ),
    }