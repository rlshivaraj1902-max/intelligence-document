import re
from typing import Any


PARENT_CHUNK_SIZE = 2000
PARENT_CHUNK_OVERLAP = 300

CHILD_CHUNK_SIZE = 700
CHILD_CHUNK_OVERLAP = 100

CHUNKING_STRATEGY = "hierarchical_semantic"


# =========================================================
# TEXT CLEANING
# =========================================================

def clean_text(text: str) -> str:
    """
    Normalize extracted document text.
    """

    if not text:
        return ""

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# =========================================================
# HEADING DETECTION
# =========================================================

def is_heading(line: str) -> bool:
    """
    Detect common heading patterns.

    This is intentionally heuristic because different
    document formats represent headings differently.
    """

    line = line.strip()

    if not line:
        return False

    # Markdown-style headings
    if re.match(r"^#{1,6}\s+", line):
        return True

    # Numbered headings:
    # 1 Introduction
    # 1.1 Background
    # 2.3.1 Architecture
    if re.match(
        r"^\d+(\.\d+)*[\.)]?\s+[A-Z]",
        line,
    ):
        return True

    # Chapter / Section / Part
    if re.match(
        r"^(chapter|section|part)\s+\d+",
        line,
        re.IGNORECASE,
    ):
        return True

    # Short all-uppercase headings
    if (
        len(line) <= 100
        and line.upper() == line
        and any(
            character.isalpha()
            for character in line
        )
    ):
        return True

    return False


# =========================================================
# SECTION DETECTION
# =========================================================

def split_into_sections(
    text: str,
) -> list[dict[str, Any]]:
    """
    Split text into logical sections using headings.

    If no heading exists, the entire input becomes one
    logical section.
    """

    cleaned_text = clean_text(text)

    if not cleaned_text:
        return []

    lines = cleaned_text.split("\n")

    sections: list[dict[str, Any]] = []

    current_title = "Document Introduction"
    current_lines: list[str] = []

    for line in lines:

        stripped_line = line.strip()

        if not stripped_line:

            if (
                current_lines
                and current_lines[-1] != ""
            ):
                current_lines.append("")

            continue

        if is_heading(stripped_line):

            section_text = "\n".join(
                current_lines
            ).strip()

            if section_text:

                sections.append(
                    {
                        "section_index": len(sections),
                        "section_title": current_title,
                        "section_text": section_text,
                    }
                )

            current_title = stripped_line
            current_lines = []

        else:
            current_lines.append(
                stripped_line
            )

    section_text = "\n".join(
        current_lines
    ).strip()

    if section_text:

        sections.append(
            {
                "section_index": len(sections),
                "section_title": current_title,
                "section_text": section_text,
            }
        )

    return sections


# =========================================================
# TEXT CHUNKING WITH OVERLAP
# =========================================================

def split_text_with_overlap(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    """
    Split text into chunks while trying to preserve
    paragraph, sentence, and word boundaries.
    """

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError(
            "chunk_size must be greater than 0"
        )

    if chunk_overlap < 0:
        raise ValueError(
            "chunk_overlap cannot be negative"
        )

    if chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be smaller than chunk_size"
        )

    cleaned_text = clean_text(text)

    if not cleaned_text:
        return []

    chunks: list[str] = []

    start = 0
    text_length = len(cleaned_text)

    while start < text_length:

        end = min(
            start + chunk_size,
            text_length,
        )

        if end < text_length:

            paragraph_break = cleaned_text.rfind(
                "\n\n",
                start,
                end,
            )

            sentence_breaks = [
                cleaned_text.rfind(
                    ". ",
                    start,
                    end,
                ),
                cleaned_text.rfind(
                    "? ",
                    start,
                    end,
                ),
                cleaned_text.rfind(
                    "! ",
                    start,
                    end,
                ),
            ]

            sentence_break = max(
                sentence_breaks
            )

            space_break = cleaned_text.rfind(
                " ",
                start,
                end,
            )

            minimum_good_boundary = (
                start + chunk_size // 2
            )

            if (
                paragraph_break
                >= minimum_good_boundary
            ):
                end = paragraph_break

            elif (
                sentence_break
                >= minimum_good_boundary
            ):
                end = sentence_break + 1

            elif (
                space_break
                >= minimum_good_boundary
            ):
                end = space_break

        chunk = cleaned_text[
            start:end
        ].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = (
            end - chunk_overlap
        )

        if next_start <= start:
            next_start = end

        start = next_start

    return chunks


# =========================================================
# HIERARCHICAL CHUNKING FOR ONE DOCUMENT UNIT
# =========================================================

def create_unit_hierarchical_chunks(
    text: str,
    unit_number: int,
    unit_type: str,
    modality: str = "text",
    table_data: dict[str, Any] | None = None,
    parent_chunk_size: int = PARENT_CHUNK_SIZE,
    parent_chunk_overlap: int = PARENT_CHUNK_OVERLAP,
    child_chunk_size: int = CHILD_CHUNK_SIZE,
    child_chunk_overlap: int = CHILD_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    """
    Create hierarchical chunks for one document unit.

    A unit can represent:
    - PDF page
    - PPTX slide
    - DOCX logical document
    - TXT logical document
    """

    sections = split_into_sections(text)

    if not sections:
        return []

    chunks: list[dict[str, Any]] = []

    parent_index = 0
    child_index = 0

    for section in sections:

        section_title = section[
            "section_title"
        ]

        section_text = section[
            "section_text"
        ]

        parent_chunks = split_text_with_overlap(
            section_text,
            chunk_size=parent_chunk_size,
            chunk_overlap=parent_chunk_overlap,
        )

        for parent_text in parent_chunks:

            current_parent_index = (
                parent_index
            )

            chunks.append(
                {
                    "chunk_level": "parent",
                    "chunk_index": parent_index,
                    "parent_chunk_index": None,
                    "unit_number": unit_number,
                    "unit_type": unit_type,
                    "section_index": section[
                        "section_index"
                    ],
                    "section_title": section_title,
                    "chunk_text": parent_text,
                    "embedding_text": build_embedding_text(
                        section_title=section_title,
                        unit_number=unit_number,
                        unit_type=unit_type,
                        chunk_text=parent_text,
                    ),
                    "chunking_strategy": CHUNKING_STRATEGY,
                    "modality": modality,
                    "table_data": table_data,
                }
            )

            parent_index += 1

            child_chunks = split_text_with_overlap(
                parent_text,
                chunk_size=child_chunk_size,
                chunk_overlap=child_chunk_overlap,
            )

            for child_text in child_chunks:

                chunks.append(
                    {
                        "chunk_level": "child",
                        "chunk_index": child_index,
                        "parent_chunk_index": (
                            current_parent_index
                        ),
                        "unit_number": unit_number,
                        "unit_type": unit_type,
                        "section_index": section[
                            "section_index"
                        ],
                        "section_title": section_title,
                        "chunk_text": child_text,
                        "embedding_text": build_embedding_text(
                            section_title=section_title,
                            unit_number=unit_number,
                            unit_type=unit_type,
                            chunk_text=child_text,
                        ),
                        "chunking_strategy": CHUNKING_STRATEGY,
                        "modality": modality,
                        "table_data": table_data,
                    }
                )

                child_index += 1

    return chunks


# =========================================================
# DOCUMENT-LEVEL HIERARCHICAL CHUNKING
# =========================================================

def create_hierarchical_chunks_from_units(
    document_units: list[dict[str, Any]],
    parent_chunk_size: int = PARENT_CHUNK_SIZE,
    parent_chunk_overlap: int = PARENT_CHUNK_OVERLAP,
    child_chunk_size: int = CHILD_CHUNK_SIZE,
    child_chunk_overlap: int = CHILD_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    """
    Create hierarchical chunks across all normalized
    document units.

    Parent indexes are globally unique within the
    document.
    """

    all_chunks: list[dict[str, Any]] = []

    global_parent_index = 0
    global_child_index = 0

    for unit in document_units:

        unit_number = unit[
            "unit_number"
        ]

        unit_type = unit[
            "unit_type"
        ]

        modality = unit.get("modality", "text")
        table_data = unit.get("table_data")

        unit_text = unit[
            "text"
        ]

        unit_chunks = create_unit_hierarchical_chunks(
            text=unit_text,
            unit_number=unit_number,
            unit_type=unit_type,
            modality=modality,
            table_data=table_data,
            parent_chunk_size=parent_chunk_size,
            parent_chunk_overlap=parent_chunk_overlap,
            child_chunk_size=child_chunk_size,
            child_chunk_overlap=child_chunk_overlap,
        )

        local_parent_to_global: dict[
            int,
            int,
        ] = {}

        # -------------------------------------------------
        # Parents
        # -------------------------------------------------

        for chunk in unit_chunks:

            if chunk["chunk_level"] != "parent":
                continue

            local_parent_index = chunk[
                "chunk_index"
            ]

            global_parent_index_value = (
                global_parent_index
            )

            local_parent_to_global[
                local_parent_index
            ] = global_parent_index_value

            all_chunks.append(
                {
                    **chunk,
                    "chunk_index": (
                        global_parent_index_value
                    ),
                    "parent_chunk_index": None,
                }
            )

            global_parent_index += 1

        # -------------------------------------------------
        # Children
        # -------------------------------------------------

        for chunk in unit_chunks:

            if chunk["chunk_level"] != "child":
                continue

            local_parent_index = chunk[
                "parent_chunk_index"
            ]

            global_parent_index_value = (
                local_parent_to_global.get(
                    local_parent_index
                )
            )

            if global_parent_index_value is None:
                raise ValueError(
                    "Parent chunk mapping failed "
                    f"for child chunk "
                    f"{chunk['chunk_index']}"
                )

            all_chunks.append(
                {
                    **chunk,
                    "chunk_index": global_child_index,
                    "parent_chunk_index": (
                        global_parent_index_value
                    ),
                }
            )

            global_child_index += 1

    return all_chunks


# =========================================================
# LEGACY CHUNKING FUNCTION
# =========================================================

def split_into_chunks(
    text: str,
    chunk_size: int = 3000,
    chunk_overlap: int = 500,
) -> list[str]:
    """
    Backward-compatible simple chunking function.
    """

    return split_text_with_overlap(
        text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )


def build_embedding_text(
    section_title: str,
    unit_number: int,
    unit_type: str,
    chunk_text: str,
) -> str:
    """Build a self-contained representation for semantic retrieval."""

    return (
        f"Document {unit_type} {unit_number}. "
        f"Section: {section_title}.\n\n"
        f"{chunk_text.strip()}"
    )


def create_hierarchical_chunks(
    text: str,
    **kwargs: Any,
) -> list[dict[str, Any]]:
    """Create hierarchical chunks for a single logical document unit."""

    return create_unit_hierarchical_chunks(
        text=text,
        unit_number=1,
        unit_type="document",
        **kwargs,
    )