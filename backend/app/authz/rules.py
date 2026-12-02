"""Building blocks of the policies.

A rule answers one yes/no question about (user, resource, context). Rules are looked up
by name from policies.json, so changing who may do what means editing that file, not code.

`resource` is a Project or a Task. A Task has `.project`; a Project does not, which is why
`_project_of` can accept either.
"""
from app.enums import TaskStatus

# Fields that must be filled in before a task may be marked as completed
REQUIRED_FOR_COMPLETION = ("title", "description", "due_date", "priority")


def _project_of(resource):
    return getattr(resource, "project", resource)


def is_project_member(user, resource, context) -> bool:
    return any(m.user_id == user.id for m in _project_of(resource).members)


def is_project_owner(user, resource, context) -> bool:
    return _project_of(resource).owner_id == user.id


def is_task_creator(user, resource, context) -> bool:
    return resource.creator_id == user.id


def is_task_assignee(user, resource, context) -> bool:
    return resource.assignee_id is not None and resource.assignee_id == user.id


def task_is_todo(user, resource, context) -> bool:
    return resource.status == TaskStatus.TODO.value


def task_has_assignee(user, resource, context) -> bool:
    return resource.assignee_id is not None


def task_info_complete(user, resource, context) -> bool:
    for field in REQUIRED_FOR_COMPLETION:
        value = getattr(resource, field, None)
        if value is None or (isinstance(value, str) and not value.strip()):
            return False
    return True


RULES = {
    "is_project_member": is_project_member,
    "is_project_owner": is_project_owner,
    "is_task_creator": is_task_creator,
    "is_task_assignee": is_task_assignee,
    "task_is_todo": task_is_todo,
    "task_has_assignee": task_has_assignee,
    "task_info_complete": task_info_complete,
}
