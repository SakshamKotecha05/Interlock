from interlock.actions.models import RegisteredAction

_ACTIONS = {
    ("feature_flags.update", "1.3"): RegisteredAction(
        tool_id="feature_flags.update",
        tool_version="1.3",
        display_name="Update feature flag",
        risk_class="critical",
        reversibility="reversible",
        allowed_environments=["sandbox", "staging", "production-in"],
        required_scopes=["feature_flags:write"],
        default_review_role="operations_lead",
    ),
    ("service_replicas.scale", "1.0"): RegisteredAction(
        tool_id="service_replicas.scale",
        tool_version="1.0",
        display_name="Scale service replicas",
        risk_class="high",
        reversibility="reversible",
        allowed_environments=["sandbox", "staging", "production-in"],
        required_scopes=["deployments:scale"],
        default_review_role="operations_lead",
    ),
}


def get_registered_action(tool_id: str, tool_version: str) -> RegisteredAction:
    try:
        return _ACTIONS[(tool_id, tool_version)]
    except KeyError as error:
        raise ValueError(f"Action is not registered: {tool_id}@{tool_version}") from error
