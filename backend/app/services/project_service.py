"""Project business logic. Authorization is delegated to app.authz; nothing here checks roles."""
import logging

from sqlalchemy import func, select, update

from app.authz import authorize
from app.authz.filters import visible_project_ids, visible_projects
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import Project, ProjectMember, Task, User
from app.schemas.project import MemberAdd, ProjectCreate, ProjectUpdate
from app.utils.pagination import paginate

logger = logging.getLogger("app.projects")


def get_project_or_404(db, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise NotFoundError("Project not found")
    return project


def create_project(db, user: User, data: ProjectCreate) -> Project:
    project = Project(name=data.name.strip(), description=data.description, owner_id=user.id)
    project.members.append(ProjectMember(user_id=user.id))  # the owner is always a member
    db.add(project)
    db.commit()
    db.refresh(project)
    logger.info("Project created: id=%s owner=%s", project.id, user.id)
    return project


def list_projects(db, user: User, page: int, page_size: int, search: str | None):
    query = visible_projects(user).order_by(Project.created_at.desc(), Project.id.desc())
    if search:
        query = query.where(Project.name.ilike(f"%{search}%"))
    return paginate(db, query, page, page_size)


def get_project(db, user: User, project_id: int) -> Project:
    project = get_project_or_404(db, project_id)
    authorize(user, "project:view", project)
    return project


def update_project(db, user: User, project_id: int, data: ProjectUpdate) -> Project:
    project = get_project_or_404(db, project_id)
    authorize(user, "project:update", project)
    changes = data.model_dump(exclude_unset=True)
    for field in ("name", "status"):
        if field in changes and changes[field] is None:
            raise BadRequestError(f"'{field}' cannot be null")
    if "name" in changes:
        changes["name"] = changes["name"].strip()
    if "description" in changes and changes["description"] is None:
        changes["description"] = ""
    for field, value in changes.items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


def delete_project(db, user: User, project_id: int) -> None:
    project = get_project_or_404(db, project_id)
    authorize(user, "project:delete", project)
    db.delete(project)  # members and tasks are removed by the cascade
    db.commit()
    logger.info("Project deleted: id=%s by user=%s", project_id, user.id)


def add_member(db, user: User, project_id: int, data: MemberAdd) -> Project:
    project = get_project_or_404(db, project_id)
    authorize(user, "project:manage_members", project)
    target = db.scalar(select(User).where(User.email == data.email.lower()))
    if target is None:
        raise NotFoundError("No registered user has that email")
    if any(m.user_id == target.id for m in project.members):
        raise ConflictError("That user is already a member")
    project.members.append(ProjectMember(user_id=target.id))
    db.commit()
    db.refresh(project)
    return project


def remove_member(db, user: User, project_id: int, member_id: int) -> Project:
    project = get_project_or_404(db, project_id)
    authorize(user, "project:manage_members", project)
    if member_id == project.owner_id:
        raise BadRequestError("The project owner cannot be removed")
    membership = next((m for m in project.members if m.user_id == member_id), None)
    if membership is None:
        raise NotFoundError("That user is not a member of this project")
    # Tasks assigned to the removed member become unassigned
    db.execute(
        update(Task)
        .where(Task.project_id == project.id, Task.assignee_id == member_id)
        .values(assignee_id=None)
    )
    db.delete(membership)
    db.commit()
    db.refresh(project)
    return project


def dashboard_stats(db, user: User) -> dict:
    ids = visible_project_ids(user)
    task_count = select(func.count()).select_from(Task).where(Task.project_id.in_(ids))
    project_count = select(func.count()).select_from(Project).where(Project.id.in_(ids))

    total_tasks = db.scalar(task_count) or 0
    completed = db.scalar(task_count.where(Task.status == "completed")) or 0
    return {
        "total_projects": db.scalar(project_count) or 0,
        "active_projects": db.scalar(project_count.where(Project.status == "active")) or 0,
        "total_tasks": total_tasks,
        "completed_tasks": completed,
        "pending_tasks": total_tasks - completed,
    }
