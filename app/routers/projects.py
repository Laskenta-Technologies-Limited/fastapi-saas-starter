import math

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import PLAN_LIMITS, get_current_user
from ..models import Project, User
from ..schemas import Page, ProjectCreate, ProjectOut, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])


def _get_owned(db: Session, project_id: int, user: User) -> Project:
    project = db.get(Project, project_id)
    if not project or (project.owner_id != user.id and not user.is_admin):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return project


@router.get("", response_model=Page)
def list_projects(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = select(Project).where(Project.owner_id == user.id)
    if search:
        query = query.where(Project.name.ilike(f"%{search}%"))
    if status_filter:
        query = query.where(Project.status == status_filter)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Project.created_at.desc()).offset((page - 1) * size).limit(size)).all()
    return Page(items=[ProjectOut.model_validate(p).model_dump() for p in rows], total=total, page=page,
                size=size, pages=math.ceil(total / size) if total else 0)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = db.scalar(select(func.count(Project.id)).where(Project.owner_id == user.id))
    limit = PLAN_LIMITS.get(user.plan, 0)
    if count >= limit and not user.is_admin:
        raise HTTPException(status.HTTP_402_PAYMENT_REQUIRED,
                            f"The {user.plan} plan allows {limit} projects. Upgrade to create more.")
    project = Project(name=data.name, description=data.description, owner_id=user.id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_owned(db, project_id, user)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, data: ProjectUpdate, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    project = _get_owned(db, project_id, user)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_get_owned(db, project_id, user))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
