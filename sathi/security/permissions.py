"""Default-deny policy for future SATHI tools."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ActionDecision:
    allowed: bool
    requires_confirmation: bool
    reason: str


SENSITIVE_ACTIONS = {
    "delete_file",
    "send_email",
    "run_shell_command",
    "shutdown",
    "restart",
    "install_software",
    "modify_system_settings",
}


def evaluate_action(action_name: str, user_confirmed: bool = False) -> ActionDecision:
    if action_name in SENSITIVE_ACTIONS:
        if user_confirmed:
            return ActionDecision(True, False, "Explicit user confirmation supplied.")
        return ActionDecision(False, True, "This action requires explicit user confirmation.")
    return ActionDecision(False, False, "Unknown actions are denied by default.")
