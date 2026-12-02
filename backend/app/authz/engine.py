"""Policy engine: the one place where authorization decisions are made.

    authorize(user, action, resource)

Policies are loaded from policies.json. Each action lists rule names:
  "all": every rule must pass
  "any": at least one rule must pass
If both are present both conditions apply. An action with no policy is denied (default deny).
"""
import json
import logging
from dataclasses import dataclass
from pathlib import Path

from app.authz.rules import RULES
from app.core.exceptions import PermissionDenied

logger = logging.getLogger("app.authz")
DEFAULT_POLICY_FILE = Path(__file__).with_name("policies.json")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    action: str
    reason: str


class PolicyEngine:
    def __init__(self, policies: dict, rules: dict):
        self.policies = policies
        self.rules = rules
        self._validate()

    @classmethod
    def from_file(cls, path=DEFAULT_POLICY_FILE, rules=None) -> "PolicyEngine":
        with open(path, encoding="utf-8") as fh:
            return cls(json.load(fh), rules or RULES)

    def _validate(self) -> None:
        """Fail at start-up, not at request time, if a policy names an unknown rule."""
        for action, policy in self.policies.items():
            for name in list(policy.get("all", [])) + list(policy.get("any", [])):
                if name not in self.rules:
                    raise ValueError(f"Policy '{action}' uses unknown rule '{name}'")

    def decide(self, user, action: str, resource, context=None) -> Decision:
        policy = self.policies.get(action)
        if policy is None:
            return Decision(False, action, f"No policy defined for '{action}'")
        ctx = context or {}

        all_ok = all(self.rules[name](user, resource, ctx) for name in policy.get("all", []))
        any_rules = policy.get("any", [])
        any_ok = not any_rules or any(self.rules[name](user, resource, ctx) for name in any_rules)

        if all_ok and any_ok:
            return Decision(True, action, "allowed")
        return Decision(False, action, policy.get("message", "You are not allowed to do that"))

    def is_allowed(self, user, action: str, resource, context=None) -> bool:
        return self.decide(user, action, resource, context).allowed

    def authorize(self, user, action: str, resource, context=None) -> None:
        decision = self.decide(user, action, resource, context)
        if not decision.allowed:
            logger.info("DENY user=%s action=%s", getattr(user, "id", None), action)
            raise PermissionDenied(decision.reason, details={"action": action})
