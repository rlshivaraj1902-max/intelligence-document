from pathlib import Path

from app.services.ocr_service import extract_pdf_with_ocr, get_ocr_summary

PDF_PATH = Path("uploads/your_scanned_file.pdf")


def main():
    print()
    print("===================================")
    print("OCR DOCUMENT TEST")
    print("===================================")

    print(f"File: {PDF_PATH}")

    units = extract_pdf_with_ocr(PDF_PATH)
    summary = get_ocr_summary(units)

    print()
    print(f"Total pages       : {summary['total_pages']}")
    print(f"Native text pages : {summary['native_text_pages']}")
    print(f"OCR pages         : {summary['ocr_pages']}")

    print()
    print("===================================")

    for unit in units:
        print()
        print(f"Page : {unit['unit_number']}")
        print(f"Method : {unit['extraction_method']}")
        print(f"OCR used : {unit['ocr_used']}")
        print("Text:")
        print(unit["text"][:1000])
        print()
        print("-----------------------------------")

    print()
    print("OCR test completed.")


if __name__ == "__main__":
    main()
