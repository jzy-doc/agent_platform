import os
import uuid
from typing import List
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from auth import get_current_user, hash_password, verify_password, create_access_token
from config import get_settings
from database import get_db
from models import User, KnowledgeBase, Document, ChatMessage
from schemas import (
    UserCreate, UserLogin, UserOut, UserSettingsUpdate,
    KnowledgeBaseCreate, KnowledgeBaseOut, DocumentOut,
    ChatMessageOut, ChatStreamRequest, Token
)
from rag_engine import RAGEngine

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()


@router.post("/register", response_model=Token)
def register(data: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == data.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        model=settings.default_model,
        ai_base_url=settings.ai_base_url,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    user_dir = Path(settings.data_dir) / str(user.id)
    (user_dir / "kb").mkdir(parents=True, exist_ok=True)
    (user_dir / "chat_history").mkdir(parents=True, exist_ok=True)

    token = create_access_token(data={"sub": user.id})
    return Token(access_token=token)


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = create_access_token(data={"sub": user.id})
    return Token(access_token=token)
