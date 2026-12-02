"""End-to-end checks that each policy in the assignment is enforced through the API."""
import pytest

from tests.api.conftest import API


@pytest.fixture
def world(client, signup):
    """owner owns the project; alice and bob are members; carol is not a member."""
    owner, alice, bob, carol = (signup(n) for n in ("owner", "alice", "bob", "carol"))
    response = client.post(
        f"{API}/projects", json={"name": "Apollo", "description": "Moon"}, headers=owner["headers"]
    )
    assert response.status_code == 201, response.text
    project_id = response.json()["data"]["id"]
    for member in (alice, bob):
        added = client.post(
            f"{API}/projects/{project_id}/members", json={"email": member["email"]}, headers=owner["headers"]
        )
        assert added.status_code == 201, added.text
    return {"client": client, "project_id": project_id, "owner": owner, "alice": alice, "bob": bob, "carol": carol}


def make_task(world, who="alice", **fields):
    body = {"title": "Task", "description": "Details", "due_date": "2026-12-31", "priority": "medium"}
    body.update(fields)
    response = world["client"].post(
        f"{API}/projects/{world['project_id']}/tasks", json=body, headers=world[who]["headers"]
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


# ---------- projects ----------


def test_project_visibility_only_members(world):
    c, pid = world["client"], world["project_id"]
    assert c.get(f"{API}/projects/{pid}", headers=world["alice"]["headers"]).status_code == 200
    denied = c.get(f"{API}/projects/{pid}", headers=world["carol"]["headers"])
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "forbidden"


def test_project_list_matches_visibility_policy(world):
    c = world["client"]
    carol_list = c.get(f"{API}/projects", headers=world["carol"]["headers"]).json()
    assert carol_list["data"] == [] and carol_list["meta"]["total"] == 0
    alice_list = c.get(f"{API}/projects", headers=world["alice"]["headers"]).json()
    assert [p["id"] for p in alice_list["data"]] == [world["project_id"]]


def test_missing_project_is_404(world):
    assert world["client"].get(f"{API}/projects/9999", headers=world["owner"]["headers"]).status_code == 404


def test_only_owner_can_update_project(world):
    c, pid = world["client"], world["project_id"]
    by_member = c.patch(f"{API}/projects/{pid}", json={"name": "Hacked"}, headers=world["alice"]["headers"])
    assert by_member.status_code == 403
    by_owner = c.patch(f"{API}/projects/{pid}", json={"name": "Apollo 2"}, headers=world["owner"]["headers"])
    assert by_owner.status_code == 200
    assert by_owner.json()["data"]["name"] == "Apollo 2"


def test_only_owner_can_delete_project(world):
    c, pid = world["client"], world["project_id"]
    assert c.delete(f"{API}/projects/{pid}", headers=world["alice"]["headers"]).status_code == 403
    assert c.delete(f"{API}/projects/{pid}", headers=world["owner"]["headers"]).status_code == 204
    assert c.get(f"{API}/projects/{pid}", headers=world["owner"]["headers"]).status_code == 404


def test_member_management_rules(world):
    c, pid = world["client"], world["project_id"]
    owner_h = world["owner"]["headers"]
    # a member cannot add people
    assert (
        c.post(
            f"{API}/projects/{pid}/members", json={"email": world["carol"]["email"]}, headers=world["alice"]["headers"]
        ).status_code
        == 403
    )
    # unknown email, duplicate member
    assert c.post(f"{API}/projects/{pid}/members", json={"email": "nobody@example.com"}, headers=owner_h).status_code == 404
    assert c.post(f"{API}/projects/{pid}/members", json={"email": world["bob"]["email"]}, headers=owner_h).status_code == 409
    # the owner cannot be removed
    assert c.delete(f"{API}/projects/{pid}/members/{world['owner']['id']}", headers=owner_h).status_code == 400
    # removing a member unassigns their tasks
    task = make_task(world, "alice", assignee_id=world["bob"]["id"])
    removed = c.delete(f"{API}/projects/{pid}/members/{world['bob']['id']}", headers=owner_h)
    assert removed.status_code == 200
    assert c.get(f"{API}/tasks/{task['id']}", headers=owner_h).json()["data"]["assignee"] is None


# ---------- tasks ----------


def test_only_members_can_create_tasks(world):
    c, pid = world["client"], world["project_id"]
    denied = c.post(f"{API}/projects/{pid}/tasks", json={"title": "x"}, headers=world["carol"]["headers"])
    assert denied.status_code == 403
    assert make_task(world, "alice")["creator_id"] == world["alice"]["id"]


def test_assignee_must_be_a_project_member(world):
    c, pid = world["client"], world["project_id"]
    response = c.post(
        f"{API}/projects/{pid}/tasks",
        json={"title": "x", "assignee_id": world["carol"]["id"]},
        headers=world["alice"]["headers"],
    )
    assert response.status_code == 400


def test_task_update_only_creator_or_assignee(world):
    c = world["client"]
    task = make_task(world, "alice", assignee_id=world["bob"]["id"])  # creator alice, assignee bob
    url = f"{API}/tasks/{task['id']}"
    assert c.patch(url, json={"title": "by creator"}, headers=world["alice"]["headers"]).status_code == 200
    assert c.patch(url, json={"title": "by assignee"}, headers=world["bob"]["headers"]).status_code == 200
    assert c.patch(url, json={"title": "by owner"}, headers=world["owner"]["headers"]).status_code == 403
    assert c.patch(url, json={"title": "by outsider"}, headers=world["carol"]["headers"]).status_code == 403


def test_task_delete_needs_todo_status_and_project_owner(world):
    c = world["client"]
    owner_h = world["owner"]["headers"]
    todo = make_task(world, "alice")
    assert c.delete(f"{API}/tasks/{todo['id']}", headers=world["alice"]["headers"]).status_code == 403  # not owner
    assert c.delete(f"{API}/tasks/{todo['id']}", headers=owner_h).status_code == 204

    busy = make_task(world, "alice")
    assert (
        c.patch(f"{API}/tasks/{busy['id']}", json={"status": "in_progress"}, headers=world["alice"]["headers"]).status_code
        == 200
    )
    assert c.delete(f"{API}/tasks/{busy['id']}", headers=owner_h).status_code == 403  # not todo


def test_completion_requires_assignee(world):
    c = world["client"]
    task = make_task(world, "alice")  # no assignee
    url = f"{API}/tasks/{task['id']}"
    denied = c.patch(url, json={"status": "completed"}, headers=world["alice"]["headers"])
    assert denied.status_code == 403
    assert c.get(url, headers=world["alice"]["headers"]).json()["data"]["status"] == "todo"  # nothing saved
    ok = c.patch(
        url, json={"assignee_id": world["bob"]["id"], "status": "completed"}, headers=world["alice"]["headers"]
    )
    assert ok.status_code == 200
    assert ok.json()["data"]["status"] == "completed"


def test_completion_requires_required_information(world):
    c = world["client"]
    task = make_task(world, "alice", assignee_id=world["bob"]["id"], description="")
    url = f"{API}/tasks/{task['id']}"
    assert c.patch(url, json={"status": "completed"}, headers=world["alice"]["headers"]).status_code == 403
    fixed = c.patch(
        url, json={"description": "Now documented", "status": "completed"}, headers=world["alice"]["headers"]
    )
    assert fixed.status_code == 200


def test_cannot_create_a_completed_task_without_assignee(world):
    c, pid = world["client"], world["project_id"]
    response = c.post(
        f"{API}/projects/{pid}/tasks",
        json={"title": "x", "description": "d", "due_date": "2026-12-31", "status": "completed"},
        headers=world["alice"]["headers"],
    )
    assert response.status_code == 403


def test_task_listing_pagination_search_and_filters(world):
    c, pid, h = world["client"], world["project_id"], world["alice"]["headers"]
    for i in range(12):
        make_task(
            world,
            "alice",
            title=f"Fix bug {i}" if i % 2 == 0 else f"Write docs {i}",
            priority="high" if i < 4 else "low",
        )
    first = c.get(f"{API}/projects/{pid}/tasks?page_size=5&page=3", headers=h).json()
    assert len(first["data"]) == 2
    assert first["meta"] == {"page": 3, "page_size": 5, "total": 12, "pages": 3}

    assert c.get(f"{API}/projects/{pid}/tasks?priority=high", headers=h).json()["meta"]["total"] == 4
    assert c.get(f"{API}/projects/{pid}/tasks?search=docs", headers=h).json()["meta"]["total"] == 6
    assert c.get(f"{API}/projects/{pid}/tasks?status=completed", headers=h).json()["meta"]["total"] == 0
    assert c.get(f"{API}/projects/{pid}/tasks?status=bogus", headers=h).status_code == 422
    assert c.get(f"{API}/projects/{pid}/tasks", headers=world["carol"]["headers"]).status_code == 403


def test_dashboard_stats(world):
    c, h = world["client"], world["alice"]["headers"]
    make_task(world, "alice")
    done = make_task(world, "alice", assignee_id=world["bob"]["id"])
    c.patch(f"{API}/tasks/{done['id']}", json={"status": "completed"}, headers=h)
    stats = c.get(f"{API}/dashboard/stats", headers=h).json()["data"]
    assert stats == {
        "total_projects": 1,
        "active_projects": 1,
        "total_tasks": 2,
        "completed_tasks": 1,
        "pending_tasks": 1,
    }
    empty = c.get(f"{API}/dashboard/stats", headers=world["carol"]["headers"]).json()["data"]
    assert empty["total_projects"] == 0 and empty["total_tasks"] == 0
