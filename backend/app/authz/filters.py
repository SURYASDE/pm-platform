"""Query-level policy for lists.

The "project:view" policy says a user sees only projects they are a member of. For a list
we cannot load every project and check it one by one, so the same rule is applied inside
the SQL query here. tests/api/test_projects_tasks.py checks both stay in agreement.
"""
from sqlalchemy import select

from app.models import Project, ProjectMember


def visible_project_ids(user):
    return select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)


def visible_projects(user):
    return select(Project).where(Project.id.in_(visible_project_ids(user)))
