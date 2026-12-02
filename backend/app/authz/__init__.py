"""Public API of the authorization layer: `authorize(user, action, resource)`."""
from functools import lru_cache

from app.authz.engine import Decision, PolicyEngine


@lru_cache
def get_engine() -> PolicyEngine:
    return PolicyEngine.from_file()


def authorize(user, action, resource, context=None) -> None:
    """Raise PermissionDenied (HTTP 403) unless the policy allows `user` to do `action` on `resource`."""
    get_engine().authorize(user, action, resource, context)


def is_allowed(user, action, resource, context=None) -> bool:
    return get_engine().is_allowed(user, action, resource, context)


__all__ = ["authorize", "is_allowed", "get_engine", "PolicyEngine", "Decision"]
