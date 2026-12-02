import io
import os
from functools import lru_cache
from pathlib import Path
from pypdf import PdfReader
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
from app.knowledge.vector_store import COLLECTION_NAME, get_vector_store

ALLOWED_EXTENSIONS = {".md", ".markdown", ".pdf"}


@lru_cache(maxsize=1)
def _get_db_engine() -> Engine:
    db_url = (os.getenv("DATABASE_URL") or "").strip()
    if not db_url:
        raise ValueError("DATABASE_URL is not defined in the environment.")
    return create_engine(db_url)


def _extract_chunks_from_markdown(content: str) -> list[Document]:
    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "titulo"), ("##", "secao"), ("###", "subsecao")],
        strip_headers=False,
    )
    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1500,
        chunk_overlap=150,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    header_docs = md_splitter.split_text(content)
    return char_splitter.split_documents(header_docs)


def _extract_chunks_from_pdf(file_bytes: bytes) -> list[Document]:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages_docs = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages_docs.append(
                Document(page_content=text, metadata={"page": page_num})
            )

    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1200,
        chunk_overlap=200,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return char_splitter.split_documents(pages_docs)


def upsert_knowledge_document(
    filename: str,
    file_bytes: bytes,
    category: str = "general",
) -> int:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Formatted file type '{ext}' is not supported. Allowed types: {ALLOWED_EXTENSIONS}")

    if ext in {".md", ".markdown"}:
        content = file_bytes.decode("utf-8")
        chunks = _extract_chunks_from_markdown(content)
    else:
        chunks = _extract_chunks_from_pdf(file_bytes)

    if not chunks:
        raise ValueError(f"No content could be extracted from the file '{filename}'.")
    
    delete_knowledge_document(filename)

    chunk_ids = []
    for idx, chunk in enumerate(chunks, start=1):
        chunk.metadata["source"] = filename
        chunk.metadata["category"] = category
        chunk.metadata["chunk_index"] = idx
        chunk_ids.append(f"{filename}::chunk_{idx}")

    vector_store = get_vector_store()
    vector_store.add_documents(chunks, ids=chunk_ids)
    return len(chunks)


def delete_knowledge_document(filename: str) -> None:
    query = text("""
        DELETE FROM langchain_pg_embedding
        WHERE collection_id = (
            SELECT uuid FROM langchain_pg_collection WHERE name = :collection_name
        )
        AND cmetadata->>'source' = :filename
    """)

    with _get_db_engine().begin() as conn:
        conn.execute(
            query,
            {"collection_name": COLLECTION_NAME, "filename": filename},
        )