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

    if not text:
        return ""

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = re.sub(
        r"[ \t]+",
        " ",
        text,
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    return text.strip()


# =========================================================
# TABLE DATA → SEARCHABLE TEXT
# =========================================================

def table_data_to_text(
    table_data: Any,
) -> str:

    if not table_data:
        return ""

    if isinstance(
        table_data,
        dict,
    ):

        existing_text = table_data.get(
            "text"
        )

        if isinstance(
            existing_text,
            str,
        ):

            existing_text = (
                existing_text.strip()
            )

            if existing_text:
                return existing_text

        headers = table_data.get(
            "headers",
            [],
        )

        rows = table_data.get(
            "rows",
            [],
        )

        lines: list[str] = [
            "TABLE"
        ]

        if headers:

            lines.append(
                "Columns: "
                + " | ".join(
                    str(header).strip()
                    for header in headers
                    if header is not None
                )
            )

        for row_index, row in enumerate(
            rows,
            start=1,
        ):

            values: list[str] = []

            if isinstance(
                row,
                dict,
            ):

                for key, value in row.items():

                    values.append(
                        f"{key}: {value}"
                    )

            elif isinstance(
                row,
                (list, tuple),
            ):

                for column_index, value in enumerate(
                    row
                ):

                    if (
                        column_index
                        < len(headers)
                    ):

                        column_name = headers[
                            column_index
                        ]

                    else:

                        column_name = (
                            f"Column "
                            f"{column_index + 1}"
                        )

                    values.append(
                        f"{column_name}: {value}"
                    )

            else:

                values.append(
                    str(row)
                )

            if values:

                lines.append(
                    f"Row {row_index}: "
                    + " | ".join(values)
                )

        return "\n".join(
            lines
        ).strip()

    if isinstance(
        table_data,
        list,
    ):

        parts: list[str] = []

        for index, table in enumerate(
            table_data,
            start=1,
        ):

            text = table_data_to_text(
                table
            )

            if text:

                parts.append(
                    f"TABLE {index}\n{text}"
                )

        return "\n\n".join(
            parts
        ).strip()

    return str(
        table_data
    ).strip()


# =========================================================
# HEADING DETECTION
# =========================================================

def is_heading(
    line: str,
) -> bool:

    line = line.strip()

    if not line:
        return False

    if re.match(
        r"^#{1,6}\s+",
        line,
    ):
        return True

    if re.match(
        r"^\d+(\.\d+)*[\.)]?\s+[A-Z]",
        line,
    ):
        return True

    if re.match(
        r"^(chapter|section|part)\s+\d+",
        line,
        re.IGNORECASE,
    ):
        return True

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

    cleaned_text = clean_text(
        text
    )

    if not cleaned_text:
        return []

    lines = cleaned_text.split(
        "\n"
    )

    sections: list[
        dict[str, Any]
    ] = []

    current_title = (
        "Document Introduction"
    )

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

        if is_heading(
            stripped_line
        ):

            section_text = "\n".join(
                current_lines
            ).strip()

            if section_text:

                sections.append(
                    {
                        "section_index": len(
                            sections
                        ),
                        "section_title": current_title,
                        "section_text": section_text,
                    }
                )

            current_title = (
                stripped_line
            )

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
                "section_index": len(
                    sections
                ),
                "section_title": current_title,
                "section_text": section_text,
            }
        )

    return sections


# =========================================================
# OVERLAPPING CHUNKING
# =========================================================

def split_text_with_overlap(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:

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

    cleaned_text = clean_text(
        text
    )

    if not cleaned_text:
        return []

    chunks: list[str] = []

    start = 0
    text_length = len(
        cleaned_text
    )

    while start < text_length:

        end = min(
            start + chunk_size,
            text_length,
        )

        if end < text_length:

            paragraph_break = (
                cleaned_text.rfind(
                    "\n\n",
                    start,
                    end,
                )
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

            space_break = (
                cleaned_text.rfind(
                    " ",
                    start,
                    end,
                )
            )

            minimum_good_boundary = (
                start
                + chunk_size // 2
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

                end = (
                    sentence_break
                    + 1
                )

            elif (
                space_break
                >= minimum_good_boundary
            ):

                end = space_break

        chunk = cleaned_text[
            start:end
        ].strip()

        if chunk:
            chunks.append(
                chunk
            )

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
# EMBEDDING TEXT
# =========================================================

def build_embedding_text(
    section_title: str,
    unit_number: int,
    unit_type: str,
    chunk_text: str,
) -> str:

    return (
        f"Document {unit_type} "
        f"{unit_number}. "
        f"Section: "
        f"{section_title}.\n\n"
        f"{chunk_text.strip()}"
    )


# =========================================================
# UNIT HIERARCHICAL CHUNKING
# =========================================================

def create_unit_hierarchical_chunks(
    text: str,
    unit_number: int,
    unit_type: str,
    modality: str = "text",
    table_data: Any = None,
    parent_chunk_size: int = PARENT_CHUNK_SIZE,
    parent_chunk_overlap: int = PARENT_CHUNK_OVERLAP,
    child_chunk_size: int = CHILD_CHUNK_SIZE,
    child_chunk_overlap: int = CHILD_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:

    sections = split_into_sections(
        text
    )

    table_text = table_data_to_text(
        table_data
    )

    if table_text:

        sections.append(
            {
                "section_index": len(
                    sections
                ),
                "section_title": "Table Data",
                "section_text": table_text,
            }
        )

    if not sections:
        return []

    chunks: list[
        dict[str, Any]
    ] = []

    parent_index = 0
    child_index = 0

    for section in sections:

        section_title = section[
            "section_title"
        ]

        section_text = section[
            "section_text"
        ]

        parent_chunks = (
            split_text_with_overlap(
                section_text,
                chunk_size=parent_chunk_size,
                chunk_overlap=parent_chunk_overlap,
            )
        )

        for parent_text in parent_chunks:

            current_parent_index = (
                parent_index
            )

            current_modality = (
                "table"
                if section_title
                == "Table Data"
                else modality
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
                        section_title,
                        unit_number,
                        unit_type,
                        parent_text,
                    ),
                    "chunking_strategy": (
                        CHUNKING_STRATEGY
                    ),
                    "modality": current_modality,
                    "table_data": table_data,
                }
            )

            parent_index += 1

            child_chunks = (
                split_text_with_overlap(
                    parent_text,
                    chunk_size=child_chunk_size,
                    chunk_overlap=child_chunk_overlap,
                )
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
                            section_title,
                            unit_number,
                            unit_type,
                            child_text,
                        ),
                        "chunking_strategy": (
                            CHUNKING_STRATEGY
                        ),
                        "modality": current_modality,
                        "table_data": table_data,
                    }
                )

                child_index += 1

    return chunks


# =========================================================
# DOCUMENT-LEVEL HIERARCHICAL CHUNKING
# =========================================================

def create_hierarchical_chunks_from_units(
    document_units: list[
        dict[str, Any]
    ],
    parent_chunk_size: int = PARENT_CHUNK_SIZE,
    parent_chunk_overlap: int = PARENT_CHUNK_OVERLAP,
    child_chunk_size: int = CHILD_CHUNK_SIZE,
    child_chunk_overlap: int = CHILD_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:

    all_chunks: list[
        dict[str, Any]
    ] = []

    global_parent_index = 0
    global_child_index = 0

    for unit in document_units:

        unit_number = unit[
            "unit_number"
        ]

        unit_type = unit[
            "unit_type"
        ]

        modality = unit.get(
            "modality",
            "text",
        )

        table_data = unit.get(
            "table_data"
        )

        unit_text = unit[
            "text"
        ]

        unit_chunks = (
            create_unit_hierarchical_chunks(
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
        )

        local_parent_to_global: dict[
            int,
            int,
        ] = {}

        for chunk in unit_chunks:

            if (
                chunk["chunk_level"]
                != "parent"
            ):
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

        for chunk in unit_chunks:

            if (
                chunk["chunk_level"]
                != "child"
            ):
                continue

            local_parent_index = chunk[
                "parent_chunk_index"
            ]

            global_parent_index_value = (
                local_parent_to_global.get(
                    local_parent_index
                )
            )

            if (
                global_parent_index_value
                is None
            ):

                raise ValueError(
                    "Parent chunk mapping failed "
                    f"for child chunk "
                    f"{chunk['chunk_index']}"
                )

            all_chunks.append(
                {
                    **chunk,
                    "chunk_index": (
                        global_child_index
                    ),
                    "parent_chunk_index": (
                        global_parent_index_value
                    ),
                }
            )

            global_child_index += 1

    return all_chunks


# =========================================================
# LEGACY API
# =========================================================

def split_into_chunks(
    text: str,
    chunk_size: int = 3000,
    chunk_overlap: int = 500,
) -> list[str]:

    return split_text_with_overlap(
        text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )


def create_hierarchical_chunks(
    text: str,
    **kwargs: Any,
) -> list[dict[str, Any]]:

    return create_unit_hierarchical_chunks(
        text=text,
        unit_number=1,
        unit_type="document",
        **kwargs,
    )