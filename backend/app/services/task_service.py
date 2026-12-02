"""Task business logic. Authorization is delegated to app.authz; nothing here checks roles."""
import logging

from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.authz import authorize
from app.core.exceptions import BadRequestError, NotFoundError
from app.enums import TaskStatus
from app.models import Task, User
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.project_service import get_project_or_404
from app.utils.pagination import paginate

logger = logging.getLogger("app.tasks")

NOT_NULLABLE = ("title", "status", "priority")


def _get_task_or_404(db, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Task not found")
    return task


def _check_assignee(project, assignee_id) -> None:
    if assignee_id is not None and not any(m.user_id == assignee_id for m in project.members):
        raise BadRequestError("The assignee must be a member of the project")


def create_task(db, user: User, project_id: int, data: TaskCreate) -> Task:
    project = get_project_or_404(db, project_id)
    authorize(user, "task:create", project)
    _check_assignee(project, data.assignee_id)

    task = Task(
        title=data.title.strip(),
        description=data.description,
        status=data.status,
        priority=data.priority,
        assignee_id=data.assignee_id,
        due_date=data.due_date,
        creator_id=user.id,
    )
    task.project = project  # lets the policy rules reach project members and owner
    if task.status == TaskStatus.COMPLETED.value:
        authorize(user, "task:complete", task)
    db.add(task)
    db.commit()
    db.refresh(task)
    logger.info("Task created: id=%s project=%s by user=%s", task.id, project_id, user.id)
    return task


def list_tasks(
    db, user: User, project_id: int, *, search, status, priority, assignee_id, page: int, page_size: int
):
    project = get_project_or_404(db, project_id)
    authorize(user, "task:view", project)

    query = (
        select(Task)
        .where(Task.project_id == project_id)
        .options(selectinload(Task.assignee))
        .order_by(Task.created_at.desc(), Task.id.desc())
    )
    if search:
        like = f"%{search}%"
        query = query.where(or_(Task.title.ilike(like), Task.description.ilike(like)))
    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    if assignee_id:
        query = query.where(Task.assignee_id == assignee_id)
    return paginate(db, query, page, page_size)


def get_task(db, user: User, task_id: int) -> Task:
    task = _get_task_or_404(db, task_id)
    authorize(user, "task:view", task)
    return task


def update_task(db, user: User, task_id: int, data: TaskUpdate) -> Task:
    task = _get_task_or_404(db, task_id)
    authorize(user, "task:update", task)

    changes = data.model_dump(exclude_unset=True)
    for field in NOT_NULLABLE:
        if field in changes and changes[field] is None:
            raise BadRequestError(f"'{field}' cannot be null")
    if "assignee_id" in changes:
        _check_assignee(task.project, changes["assignee_id"])
    if "title" in changes:
        changes["title"] = changes["title"].strip()
    if "description" in changes and changes["description"] is None:
        changes["description"] = ""

    for field, value in changes.items():
        setattr(task, field, value)

    # Check the completion policy against the task as it will be saved. If it is denied,
    # we raise before commit(), so the session is discarded and nothing is written.
    if task.status == TaskStatus.COMPLETED.value:
        authorize(user, "task:complete", task)

    db.commit()
    db.refresh(task)
    return task


def delete_task(db, user: User, task_id: int) -> None:
    task = _get_task_or_404(db, task_id)
    authorize(user, "task:delete", task)
    db.delete(task)
    db.commit()
    logger.info("Task deleted: id=%s by user=%s", task_id, user.id)
