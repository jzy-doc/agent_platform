from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import User
from schemas import UserOut, UserSettingsUpdate

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me/settings")
def update_settings(
    data: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data.api_key is not None:
        current_user.api_key = data.api_key
    if data.ai_base_url is not None:
        current_user.ai_base_url = data.ai_base_url
    if data.model is not None:
        current_user.model = data.model
    db.commit()
    return {"message": "Settings updated"}
