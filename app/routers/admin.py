from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from ..models import Project, User
from ..schemas import UserOut

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    is_admin: bool | None = None
    plan: Literal["free", "pro", "business"] | None = None


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    plans = dict(db.execute(select(User.plan, func.count(User.id)).group_by(User.plan)).all())
    return {
        "users": db.scalar(select(func.count(User.id))),
        "active_users": db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))),
        "projects": db.scalar(select(func.count(Project.id))),
        "users_by_plan": plans,
    }


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), limit: int = 100, offset: int = 0):
    return db.scalars(select(User).order_by(User.id).offset(offset).limit(limit)).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, data: AdminUserUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user
