from fastapi import APIRouter, Depends, Query, Response

from app.core.deps import get_current_user
from app.database import get_db
from app.models import User
from app.schemas.common import Envelope, PagedEnvelope
from app.schemas.project import (
    DashboardStats,
    MemberAdd,
    ProjectCreate,
    ProjectDetailOut,
    ProjectOut,
    ProjectUpdate,
)
from app.services import project_service
from app.utils.pagination import build_meta

router = APIRouter(tags=["Projects"])


@router.get("/projects", response_model=PagedEnvelope[ProjectOut])
def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, max_length=100),
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    items, total = project_service.list_projects(db, user, page, page_size, search)
    return PagedEnvelope(
        data=[ProjectOut.model_validate(p) for p in items],
        meta=build_meta(page, page_size, total),
    )


@router.post("/projects", status_code=201, response_model=Envelope[ProjectDetailOut])
def create_project(data: ProjectCreate, db=Depends(get_db), user: User = Depends(get_current_user)):
    project = project_service.create_project(db, user, data)
    return Envelope(data=ProjectDetailOut.model_validate(project))


@router.get("/projects/{project_id}", response_model=Envelope[ProjectDetailOut])
def get_project(project_id: int, db=Depends(get_db), user: User = Depends(get_current_user)):
    project = project_service.get_project(db, user, project_id)
    return Envelope(data=ProjectDetailOut.model_validate(project))


@router.patch("/projects/{project_id}", response_model=Envelope[ProjectDetailOut])
def update_project(
    project_id: int, data: ProjectUpdate, db=Depends(get_db), user: User = Depends(get_current_user)
):
    project = project_service.update_project(db, user, project_id, data)
    return Envelope(data=ProjectDetailOut.model_validate(project))


@router.delete("/projects/{project_id}", status_code=204, response_class=Response)
def delete_project(project_id: int, db=Depends(get_db), user: User = Depends(get_current_user)):
    project_service.delete_project(db, user, project_id)
    return Response(status_code=204)


@router.post("/projects/{project_id}/members", status_code=201, response_model=Envelope[ProjectDetailOut])
def add_member(
    project_id: int, data: MemberAdd, db=Depends(get_db), user: User = Depends(get_current_user)
):
    project = project_service.add_member(db, user, project_id, data)
    return Envelope(data=ProjectDetailOut.model_validate(project))


@router.delete("/projects/{project_id}/members/{member_id}", response_model=Envelope[ProjectDetailOut])
def remove_member(
    project_id: int, member_id: int, db=Depends(get_db), user: User = Depends(get_current_user)
):
    project = project_service.remove_member(db, user, project_id, member_id)
    return Envelope(data=ProjectDetailOut.model_validate(project))


@router.get("/dashboard/stats", response_model=Envelope[DashboardStats], tags=["Dashboard"])
def dashboard_stats(db=Depends(get_db), user: User = Depends(get_current_user)):
    return Envelope(data=DashboardStats(**project_service.dashboard_stats(db, user)))
