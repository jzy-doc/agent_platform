import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import User, KnowledgeBase, ChatMessage
from schemas import ChatMessageOut, ChatStreamRequest
from rag_engine import RAGEngine

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Support SSE EventSource token: from query ?token= or Authorization header
def get_current_user_sse(request: Request, db: Session = Depends(get_db)) -> User:
    from jose import JWTError, jwt
    from config import get_settings
    settings = get_settings()
    token = None
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:]
    else:
        token = request.query_params.get("token", "")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"], options={"verify_sub": False})
        user_id = int(payload.get("sub"))
    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


@router.get("/history/{kb_id}", response_model=List[ChatMessageOut])
def get_history(kb_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    messages = db.query(ChatMessage).filter(ChatMessage.kb_id == kb_id).order_by(ChatMessage.created_at.asc()).all()
    return messages


@router.delete("/history/{kb_id}")
def clear_history(kb_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    db.query(ChatMessage).filter(ChatMessage.kb_id == kb_id).delete()
    db.commit()
    return {"message": "Chat history cleared"}


@router.get("/stream")
async def chat_stream_get(
    kb_id: int,
    message: str,
    top_k: int = 5,
    current_user: User = Depends(get_current_user_sse),
    db: Session = Depends(get_db),
):
    return await _chat_stream_impl(kb_id, message, top_k, current_user, db)


@router.post("/stream")
async def chat_stream_post(
    data: ChatStreamRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await _chat_stream_impl(data.kb_id, data.message, data.top_k, current_user, db)


async def _chat_stream_impl(
    kb_id: int,
    message: str,
    top_k: int,
    current_user: User,
    db: Session,
):
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id
    ).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    if not current_user.api_key:
        raise HTTPException(status_code=400, detail="API key not configured. Please set your API key in Settings.")

    rag = RAGEngine(db)

    async def event_stream():
        full_response = ""
        try:
            user_msg = ChatMessage(kb_id=kb_id, role="user", content=message)
            db.add(user_msg)
            db.commit()

            async for token in rag.chat_stream(
                kb_id=kb_id,
                query=message,
                user_api_key=current_user.api_key,
                user_base_url=current_user.ai_base_url or "",
                user_model=current_user.model or "",
                top_k=top_k,
            ):
                full_response += token
                yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception as e:
            error_msg = str(e)
            yield f"data: {json.dumps({'error': error_msg})}\n\n"
            full_response = f"[ERROR: {error_msg}]"
        finally:
            await rag.close()
            if full_response and not full_response.startswith("[ERROR:"):
                try:
                    assistant_msg = ChatMessage(kb_id=kb_id, role="assistant", content=full_response)
                    db.add(assistant_msg)
                    db.commit()
                except Exception:
                    pass
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
