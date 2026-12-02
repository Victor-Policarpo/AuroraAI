from typing import Literal
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from app.core.security import require_admin_api_key
from app.knowledge.ingestion import (
    delete_knowledge_document,
    upsert_knowledge_document,
)

router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge Base (Admin)"],
    dependencies=[Depends(require_admin_api_key)],
)

CategoryForm = Literal["refund", "activation", "payments", "general"]


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_or_update_document(
    file: UploadFile = File(...),
    category: CategoryForm = Form("general"),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    file_bytes = await file.read()
    try:
        chunks_count = upsert_knowledge_document(
            filename=file.filename,
            file_bytes=file_bytes,
            category=category,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "filename": file.filename,
        "category": category,
        "chunks_indexed": chunks_count,
        "status": "indexed",
    }


@router.delete("/documents/{filename}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(filename: str):
    delete_knowledge_document(filename)