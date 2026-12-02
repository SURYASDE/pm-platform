"""Unit tests for the policy layer. They use plain objects, so no database is needed."""
from datetime import date
from types import SimpleNamespace as NS

import pytest

from app.authz.engine import PolicyEngine
from app.authz.rules import RULES
from app.core.exceptions import PermissionDenied

OWNER, MEMBER, OTHER, STRANGER = (NS(id=i) for i in (1, 2, 3, 4))


@pytest.fixture
def engine():
    return PolicyEngine.from_file()


@pytest.fixture
def project():
    return NS(owner_id=OWNER.id, members=[NS(user_id=OWNER.id), NS(user_id=MEMBER.id), NS(user_id=OTHER.id)])


def make_task(project, **overrides):
    values = dict(
        project=project,
        creator_id=MEMBER.id,
        assignee_id=OTHER.id,
        status="todo",
        title="Write docs",
        description="Explain the API",
        priority="medium",
        due_date=date(2026, 12, 20),
    )
    values.update(overrides)
    return NS(**values)


def test_every_rule_in_policy_file_exists():
    PolicyEngine.from_file(rules=RULES)  # raises ValueError for an unknown rule name


def test_unknown_rule_name_is_rejected():
    with pytest.raises(ValueError):
        PolicyEngine({"x:y": {"all": ["no_such_rule"]}}, RULES)


def test_action_without_policy_is_denied(engine, project):
    assert not engine.is_allowed(OWNER, "project:fly", project)


def test_project_view_only_members(engine, project):
    assert engine.is_allowed(MEMBER, "project:view", project)
    assert not engine.is_allowed(STRANGER, "project:view", project)


@pytest.mark.parametrize("action", ["project:update", "project:delete"])
def test_project_update_and_delete_only_owner(engine, project, action):
    assert engine.is_allowed(OWNER, action, project)
    assert not engine.is_allowed(MEMBER, action, project)
    assert not engine.is_allowed(STRANGER, action, project)


def test_task_create_only_members(engine, project):
    assert engine.is_allowed(MEMBER, "task:create", project)
    assert not engine.is_allowed(STRANGER, "task:create", project)


def test_task_update_creator_or_assignee(engine, project):
    task = make_task(project)  # creator MEMBER, assignee OTHER
    assert engine.is_allowed(MEMBER, "task:update", task)
    assert engine.is_allowed(OTHER, "task:update", task)
    assert not engine.is_allowed(OWNER, "task:update", task)  # owner is neither
    assert not engine.is_allowed(STRANGER, "task:update", task)


def test_task_update_unassigned_task_does_not_match_none(engine, project):
    task = make_task(project, assignee_id=None)
    assert not engine.is_allowed(STRANGER, "task:update", task)


def test_task_delete_needs_todo_and_owner(engine, project):
    assert engine.is_allowed(OWNER, "task:delete", make_task(project, status="todo"))
    assert not engine.is_allowed(OWNER, "task:delete", make_task(project, status="in_progress"))
    assert not engine.is_allowed(OWNER, "task:delete", make_task(project, status="completed"))
    assert not engine.is_allowed(MEMBER, "task:delete", make_task(project, status="todo"))


def test_task_complete_needs_assignee_and_full_info(engine, project):
    assert engine.is_allowed(OWNER, "task:complete", make_task(project))
    assert not engine.is_allowed(OWNER, "task:complete", make_task(project, assignee_id=None))
    assert not engine.is_allowed(OWNER, "task:complete", make_task(project, description="  "))
    assert not engine.is_allowed(OWNER, "task:complete", make_task(project, due_date=None))


def test_authorize_raises_with_policy_message(engine, project):
    with pytest.raises(PermissionDenied) as exc:
        engine.authorize(STRANGER, "project:view", project)
    assert exc.value.status_code == 403
    assert "member" in exc.value.message
