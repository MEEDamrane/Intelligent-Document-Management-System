from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app import models
from app.database import get_db
from app.services.file_service import extract_text_from_file, save_uploaded_file, ensure_storage_directories
from app.services.vector_service import VectorService, search_documents_by_keywords
from pathlib import Path
import os
import shutil

router = APIRouter()


def ensure_default_user(db: Session, user_id: int) -> models.User:
    existing_user = db.query(models.User).filter(models.User.id == user_id).first()
    if existing_user:
        return existing_user

    default_user = models.User(
        id=user_id,
        email=f"default{user_id}@example.com",
        hashed_password="default-password",
        full_name="Default User",
    )
    db.add(default_user)
    db.commit()
    db.refresh(default_user)
    return default_user


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(None),
    service: str | None = Form(None),
    category_id: int | None = Form(None),
    user_id: int | None = Form(None),
    db: Session = Depends(get_db),
):
    ensure_storage_directories()

    if not file.filename:
        raise HTTPException(status_code=400, detail="A file is required")

    allowed_extensions = {".pdf", ".txt", ".docx", ".png", ".jpg", ".jpeg"}
    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    try:
        saved_file_path = save_uploaded_file(file)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unable to save uploaded file: {str(exc)}") from exc

    file_name = Path(file.filename).stem
    title = (title or file_name.replace("_", " ").replace("-", " ").strip() or "Untitled document")
    service = service or "default"
    category_id = category_id
    user_id = user_id or 1

    try:
        owner_user = ensure_default_user(db, user_id)
        document = models.Document(
            title=title,
            service=service,
            category_id=category_id,
            owner_id=owner_user.id,
            file_path=saved_file_path,
            ocr_status="pending",
        )
        db.add(document)
        db.commit()
        db.refresh(document)

        extracted_text, ocr_status = extract_text_from_file(saved_file_path)

        document.extracted_text = extracted_text
        document.ocr_status = ocr_status
        db.commit()
        db.refresh(document)

        vector_service = VectorService()
        chunks = vector_service.chunk_text(extracted_text)
        if chunks:
            vector_service.add_document_chunks(
                document_id=document.id,
                chunks=chunks,
                metadata={
                    "title": title,
                    "service": service,
                    "category_id": category_id,
                    "user_id": user_id,
                    "file_path": saved_file_path,
                },
            )
            stored_chunks = len(chunks)
        else:
            stored_chunks = 0

        return {
            "document_id": document.id,
            "status_ocr": document.ocr_status,
            "chunks_stored": stored_chunks,
            "file_path": saved_file_path,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Document processing failed: {str(exc)}") from exc


@router.get("/")
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(models.Document).order_by(models.Document.created_at.desc()).all()
    return [
        {
            "id": doc.id,
            "title": doc.title,
            "service": doc.service,
            "category_id": doc.category_id,
            "owner_id": doc.owner_id,
            "file_path": doc.file_path,
            "ocr_status": doc.ocr_status,
            "created_at": doc.created_at,
        }
        for doc in docs
    ]


@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        if doc.file_path and os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        db.delete(doc)
        db.commit()
        return {"message": "Document deleted successfully"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(exc)}") from exc


@router.get("/search-vector")
def search_vector(query: str, limit: int = 5, db: Session = Depends(get_db)):
    if not query.strip():
        raise HTTPException(status_code=400, detail="Query is required")

    try:
        documents = db.query(models.Document).all()
        searchable_documents = [
            {
                "id": doc.id,
                "title": doc.title,
                "service": doc.service,
                "file_path": doc.file_path,
                "extracted_text": doc.extracted_text or "",
            }
            for doc in documents
        ]
        results = search_documents_by_keywords(searchable_documents, query=query, limit=limit)
        return {"query": query, "results": results}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Vector search failed: {str(exc)}") from exc
