import os
import re
from typing import List, Dict, Any
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

VECTOR_DB_DIR = Path(os.getenv("VECTOR_DB_DIR", "./storage/vector_db")).resolve()
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "ged_documents")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


def _normalize_query(query: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", query.lower()).strip()


def search_documents_by_keywords(documents: List[Dict[str, Any]], query: str, limit: int = 5) -> List[Dict[str, Any]]:
    if not query or not query.strip():
        return []

    normalized_query = _normalize_query(query)
    query_terms = [term for term in normalized_query.split() if term]
    if not query_terms:
        return []

    scored: List[Dict[str, Any]] = []
    for document in documents:
        title = str(document.get("title", "") or "")
        text = str(document.get("extracted_text", "") or "")
        content = f"{title} {text}"
        normalized_content = _normalize_query(content)

        title_matches = sum(1 for term in query_terms if term in title.lower())
        content_matches = sum(1 for term in query_terms if term in normalized_content)
        exact_phrase = 1 if normalized_query in normalized_content else 0
        score = (title_matches * 3) + (content_matches * 2) + exact_phrase

        if score > 0:
            matched_term = next((term for term in query_terms if term in normalized_content), query_terms[0])
            excerpt = text[:240] if text else title
            scored.append({
                "score": score,
                "matched_term": matched_term,
                "excerpt": excerpt,
                "metadata": {
                    "document_id": document.get("id"),
                    "title": title,
                    "service": document.get("service"),
                    "file_path": document.get("file_path"),
                },
                "distance": round(1.0 / (score + 1), 4),
            })

    scored.sort(key=lambda item: (-item["score"], item["distance"]))
    return scored[:limit]


class VectorService:
    def __init__(self):
        VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)
        self.collection = self.client.get_or_create_collection(name=COLLECTION_NAME)

    def chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 100) -> List[str]:
        if not text or not text.strip():
            return []

        words = text.split()
        chunks: List[str] = []
        start = 0
        while start < len(words):
            end = start + chunk_size
            chunk = " ".join(words[start:end])
            if chunk:
                chunks.append(chunk)
            if end >= len(words):
                break
            start = end - overlap
        return chunks

    def add_document_chunks(self, document_id: int, chunks: List[str], metadata: Dict[str, Any]) -> None:
        if not chunks:
            return

        embeddings = self.embedding_model.encode(chunks, convert_to_numpy=True).tolist()
        ids = [f"doc-{document_id}-chunk-{index}" for index in range(len(chunks))]
        normalized_metadatas = []
        for index, chunk in enumerate(chunks):
            normalized_metadata = {
                "title": str(metadata.get("title", "")),
                "service": str(metadata.get("service", "")),
                "category_id": str(metadata.get("category_id", "")),
                "user_id": str(metadata.get("user_id", "")),
                "file_path": str(metadata.get("file_path", "")),
                "document_id": str(document_id),
                "chunk_index": str(index),
            }
            normalized_metadatas.append(normalized_metadata)

        self.collection.add(
            embeddings=embeddings,
            documents=chunks,
            metadatas=normalized_metadatas,
            ids=ids,
        )

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        if not query.strip():
            return []

        query_embedding = self.embedding_model.encode([query], convert_to_numpy=True).tolist()[0]
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
        )

        output = []
        if results and results.get("documents"):
            documents = results["documents"][0]
            metadatas = results["metadatas"][0]
            distances = results["distances"][0]
            for document, metadata, distance in zip(documents, metadatas, distances):
                output.append({
                    "chunk": document,
                    "metadata": metadata,
                    "distance": distance,
                })
        return output
