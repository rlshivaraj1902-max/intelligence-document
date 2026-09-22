from unittest.mock import Mock, patch

from app.services.image_extraction_service import (
    extract_pdf_images,
    get_image_summary,
    is_useful_image,
)


def test_image_size_filter_rejects_tiny_images():
    assert is_useful_image(99, 200) is False
    assert is_useful_image(200, 200) is True


def test_extract_pdf_images_saves_useful_images(tmp_path):
    pdf_path = tmp_path / "report.pdf"
    pdf_path.touch()

    useful_image = (12, "png", 0, 200, 150, 0, 0)
    tiny_image = (13, "png", 0, 20, 20, 0, 0)
    page = Mock()
    page.get_images.return_value = [useful_image, tiny_image]
    document = Mock()
    document.__iter__ = Mock(return_value=iter([page]))
    document.extract_image.side_effect = [
        {"width": 200, "height": 150, "ext": "png", "image": b"image"},
        {"width": 20, "height": 20, "ext": "png", "image": b"tiny"},
    ]

    with patch(
        "app.services.image_extraction_service.pymupdf.open",
        return_value=document,
    ):
        images = extract_pdf_images(pdf_path)

    assert len(images) == 1
    assert images[0]["page_number"] == 1
    assert (
        tmp_path / "images" / "report" / "page_1_image_1.png"
    ).read_bytes() == b"image"
    assert get_image_summary(images) == {
        "total_images": 1,
        "embedded_images": 1,
        "page_renders": 0,
    }