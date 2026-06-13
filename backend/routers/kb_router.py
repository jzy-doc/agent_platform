import os
import uuid
import asyncio
from pathlib import Path
from typing import List

import aiofiles
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session

from auth import get_current_user
from config import get_settings
from database import get_db
from models import User, KnowledgeBase, Document
from schemas import KnowledgeBaseCreate, KnowledgeBaseOut, DocumentOut
from rag_engine import RAGEngine

router = APIRouter(prefix="/api/kb", tags=["knowledge_base"])
settings = get_settings()


def _kb_dir(user_id: int, kb_id: int) -> Path:
    return Path(settings.data_dir) / str(user_id) / "kb" / str(kb_id)


@router.get("", response_model=List[KnowledgeBaseOut])
def list_kbs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    kbs = db.query(KnowledgeBase).filter(KnowledgeBase.user_id == current_user.id).order_by(KnowledgeBase.created_at.desc()).all()
    result = []
    for kb in kbs:
        doc_count = db.query(Document).filter(Document.kb_id == kb.id).count()
        out = KnowledgeBaseOut(
            id=kb.id, name=kb.name, description=kb.description,
            doc_count=doc_count, created_at=kb.created_at
        )
        result.append(out)
    return result


@router.post("", response_model=KnowledgeBaseOut)
def create_kb(data: KnowledgeBaseCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    kb = KnowledgeBase(
        user_id=current_user.id,
        name=data.name,
        description=data.description,
    )
    db.add(kb)
    db.commit()
    db.refresh(kb)

    kb_path = _kb_dir(current_user.id, kb.id) / "docs"
    kb_path.mkdir(parents=True, exist_ok=True)

    return KnowledgeBaseOut(id=kb.id, name=kb.name, description=kb.description, doc_count=0, created_at=kb.created_at)


@router.delete("/{kb_id}")
async def delete_kb(kb_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    rag = RAGEngine(db)
    await rag.delete_kb_vectors(kb_id, current_user.id)
    await rag.close()

    kb_path = _kb_dir(current_user.id, kb_id)
    if kb_path.exists():
        import shutil
        shutil.rmtree(kb_path)

    db.delete(kb)
    db.commit()
    return {"message": "Knowledge base deleted"}


@router.get("/{kb_id}/docs", response_model=List[DocumentOut])
def list_docs(kb_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    docs = db.query(Document).filter(Document.kb_id == kb_id).order_by(Document.created_at.desc()).all()
    return docs


@router.post("/{kb_id}/upload")
async def upload_doc(
    kb_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    if not file.filename.endswith(".md"):
        raise HTTPException(status_code=400, detail="Only .md files are supported")

    docs_dir = _kb_dir(current_user.id, kb_id) / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    file_id = str(uuid.uuid4())
    safe_filename = f"{file_id}_{file.filename}"
    file_path = docs_dir / safe_filename

    content = await file.read()
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    doc = Document(
        kb_id=kb_id,
        filename=file.filename,
        file_path=str(file_path),
        chunk_count=0,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(_process_doc_background, kb_id, doc.id, str(file_path), file.filename, current_user.id)

    return {
        "id": doc.id,
        "filename": doc.filename,
        "message": "Document uploaded and processing in background",
    }


def _process_doc_background(kb_id: int, doc_id: int, file_path: str, filename: str, user_id: int):
    from database import SessionLocal
    db = SessionLocal()
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        engine = RAGEngine(db)
        loop.run_until_complete(engine.process_document(kb_id, doc_id, file_path, filename))
        loop.run_until_complete(engine.close())
        loop.close()
    except Exception as e:
        print(f"Error processing document {doc_id}: {e}")
    finally:
        db.close()


@router.delete("/{kb_id}/doc/{doc_id}")
async def delete_doc(
    kb_id: int,
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    doc = db.query(Document).filter(Document.id == doc_id, Document.kb_id == kb_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    rag = RAGEngine(db)
    await rag.delete_doc_vectors(kb_id, current_user.id, doc_id)
    await rag.close()

    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    db.delete(doc)
    db.commit()
    return {"message": "Document deleted"}
