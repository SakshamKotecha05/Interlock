from typing import Any

from interlock.actions.models import PersistedAction


def execute_registered_sandbox_action(action: PersistedAction) -> dict[str, Any]:
    if action.proposal.tool_id != "service_replicas.scale":
        raise ValueError("The sandbox connector does not expose this action")
    parameters = action.proposal.parameters
    replicas = parameters.get("replicas")
    if not isinstance(replicas, int) or not 2 <= replicas <= 10:
        raise ValueError("Replica count must remain within the approved sandbox range")
    if action.proposal.expected_resource_version != "117":
        raise ValueError("Target resource version changed and requires reassessment")
    return {
        "deployment": parameters["service"],
        "environment": parameters["environment"],
        "replicas": replicas,
        "resource_version": "118",
    }
