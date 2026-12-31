"""Prevent common credential-bearing fields from entering agent state."""
from app.guardrails.agents.agent_budget_guard import AgentGuardrailViolation

_FORBIDDEN = frozenset({
    "accesstoken", "refreshtoken", "authorization", "password", "passwordhash",
    "apikey", "clientsecret", "privatekey", "smtppassword",
    "sessiontoken", "bearertoken", "credentials", "cookie", "setcookie",
})


def reject_credential_fields(value):
    # Call only after validate_state has bounded the tree.
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            for key, child in item.items():
                normalized = "".join(c for c in key.casefold() if c.isalnum())
                if normalized in _FORBIDDEN:
                    raise AgentGuardrailViolation("AGENT_CREDENTIAL_STATE")
                stack.append(child)
        elif isinstance(item, list):
            stack.extend(item)
