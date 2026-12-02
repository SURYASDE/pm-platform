from fastapi import APIRouter, Depends, Query, Response

from app.core.deps import get_current_user
from app.database import get_db
from app.enums import TaskPriority, TaskStatus
from app.models import User
from app.schemas.common import Envelope, PagedEnvelope
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services import task_service
from app.utils.pagination import build_meta

router = APIRouter(tags=["Tasks"])


@router.get("/projects/{project_id}/tasks", response_model=PagedEnvelope[TaskOut])
def list_tasks(
    project_id: int,
    search: str | None = Query(None, max_length=100, description="Matches title or description"),
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    items, total = task_service.list_tasks(
        db,
        user,
        project_id,
        search=search,
        status=status.value if status else None,
        priority=priority.value if priority else None,
        assignee_id=assignee_id,
        page=page,
        page_size=page_size,
    )
    return PagedEnvelope(
        data=[TaskOut.model_validate(t) for t in items],
        meta=build_meta(page, page_size, total),
    )


@router.post("/projects/{project_id}/tasks", status_code=201, response_model=Envelope[TaskOut])
def create_task(
    project_id: int, data: TaskCreate, db=Depends(get_db), user: User = Depends(get_current_user)
):
    task = task_service.create_task(db, user, project_id, data)
    return Envelope(data=TaskOut.model_validate(task))


@router.get("/tasks/{task_id}", response_model=Envelope[TaskOut])
def get_task(task_id: int, db=Depends(get_db), user: User = Depends(get_current_user)):
    return Envelope(data=TaskOut.model_validate(task_service.get_task(db, user, task_id)))


@router.patch("/tasks/{task_id}", response_model=Envelope[TaskOut])
def update_task(
    task_id: int, data: TaskUpdate, db=Depends(get_db), user: User = Depends(get_current_user)
):
    task = task_service.update_task(db, user, task_id, data)
    return Envelope(data=TaskOut.model_validate(task))


@router.delete("/tasks/{task_id}", status_code=204, response_class=Response)
def delete_task(task_id: int, db=Depends(get_db), user: User = Depends(get_current_user)):
    task_service.delete_task(db, user, task_id)
    return Response(status_code=204)
