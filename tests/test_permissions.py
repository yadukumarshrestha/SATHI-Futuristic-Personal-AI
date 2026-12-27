from sathi.security.permissions import evaluate_action


def test_sensitive_action_requires_confirmation():
    decision = evaluate_action("delete_file")
    assert decision.allowed is False
    assert decision.requires_confirmation is True


def test_confirmed_sensitive_action_is_allowed_by_policy():
    decision = evaluate_action("delete_file", user_confirmed=True)
    assert decision.allowed is True
    assert decision.requires_confirmation is False


def test_unknown_action_is_denied():
    decision = evaluate_action("unregistered_action", user_confirmed=True)
    assert decision.allowed is False
