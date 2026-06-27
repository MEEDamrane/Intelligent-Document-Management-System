import os
import shutil
import uuid
from pathlib import Path
from typing import Tuple

from docx import Document as DocxDocument
from pypdf import PdfReader
from PIL import Image
import pytesseract
from pytesseract import TesseractNotFoundError

from dotenv import load_dotenv

load_dotenv()

STORAGE_DIR = Path(os.getenv("STORAGE_DIR", "./storage/documents")).resolve()


def ensure_storage_directories() -> None:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    vector_dir = Path(os.getenv("VECTOR_DB_DIR", "./storage/vector_db")).resolve()
    vector_dir.mkdir(parents=True, exist_ok=True)


def save_uploaded_file(upload_file) -> str:
    ensure_storage_directories()
    original_name = Path(upload_file.filename).name
    extension = Path(original_name).suffix.lower()
    safe_name = f"{Path(original_name).stem}-{uuid.uuid4().hex}{extension}"
    destination = STORAGE_DIR / safe_name

    with destination.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)

    return str(destination)


def extract_text_from_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)
    text_parts = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(text_parts).strip()


def extract_text_from_docx(file_path: str) -> str:
    doc = DocxDocument(file_path)
    return "\n".join([paragraph.text for paragraph in doc.paragraphs if paragraph.text]).strip()


def extract_text_from_txt(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as handle:
        return handle.read().strip()


def extract_text_from_image(file_path: str) -> str:
    image = Image.open(file_path)
    if os.getenv("TESSERACT_CMD") and os.getenv("TESSERACT_CMD") != "tesseract":
        pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_CMD")

    try:
        return pytesseract.image_to_string(image).strip()
    except TesseractNotFoundError as exc:
        raise RuntimeError("Tesseract is not installed or not available on PATH") from exc


def extract_text_from_file(file_path: str) -> Tuple[str, str]:
    extension = Path(file_path).suffix.lower()

    try:
        if extension == ".pdf":
            text = extract_text_from_pdf(file_path)
            ocr_status = "ocr_completed"
        elif extension == ".docx":
            text = extract_text_from_docx(file_path)
            ocr_status = "ocr_completed"
        elif extension == ".txt":
            text = extract_text_from_txt(file_path)
            ocr_status = "ocr_completed"
        elif extension in {".png", ".jpg", ".jpeg"}:
            text = extract_text_from_image(file_path)
            ocr_status = "ocr_completed"
        else:
            raise ValueError("Unsupported file type")

        return text, ocr_status
    except Exception as exc:
        raise RuntimeError(f"Text extraction failed: {str(exc)}") from exc
