import os
import uuid
import fitz

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def extract_text(file_path):
    """
    Extract text from PDF or TXT files.
    PDF extraction also stores page numbers.
    """

    file_path = Path(file_path)
    extracted_pages = []

    extension = file_path.suffix.lower()

    if extension == ".pdf":
        pdf_document = fitz.open(file_path)

        for page_number, page in enumerate(pdf_document, start=1):
            text = page.get_text("text")

            if text.strip():
                extracted_pages.append({
                    "page": page_number,
                    "text": text.strip()
                })

        pdf_document.close()

    elif extension == ".txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
            text = file.read()

        if text.strip():
            extracted_pages.append({
                "page": 1,
                "text": text.strip()
            })

    else:
        raise ValueError("Only PDF and TXT files are supported.")

    return extracted_pages


def create_chunks(extracted_pages, chunk_size=800, overlap=150):
    """
    Divide extracted text into smaller overlapping chunks.
    Each chunk keeps its original page number.
    """

    chunks = []

    for page_data in extracted_pages:
        text = page_data["text"]
        page_number = page_data["page"]

        start = 0

        while start < len(text):
            end = start + chunk_size

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_id": str(uuid.uuid4()),
                    "text": chunk_text,
                    "page": page_number
                })

            start += chunk_size - overlap

    return chunks


def process_document(file_path):
    """
    Extract text and create chunks from an uploaded document.
    """

    extracted_pages = extract_text(file_path)
    chunks = create_chunks(extracted_pages)

    return {
        "filename": Path(file_path).name,
        "total_pages": len(extracted_pages),
        "total_chunks": len(chunks),
        "chunks": chunks
    }