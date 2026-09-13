import re


def clean_text(text: str) -> str:                    #it will cleans the text by removing unwanted characters,extra spaces,and normalizing line endings.
    # Replace Windows-style line endings
    text = text.replace("\r\n", "\n")

    # Replace remaining carriage returns
    text = text.replace("\r", "\n")

    # Remove excessive spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Remove spaces at the beginning/end of each line
    lines = [line.strip() for line in text.split("\n")]

    # Remove empty lines
    lines = [line for line in lines if line]

    # Join everything back together
    cleaned_text = "\n".join(lines)

    # Prevent excessive blank lines
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text)

    return cleaned_text.strip()