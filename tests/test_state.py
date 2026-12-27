import pytest

from sathi.state import LocalStateStore


def test_settings_defaults_and_persistence(tmp_path):
    store = LocalStateStore(tmp_path / "state.sqlite3")
    assert store.get_settings() == {
        "voice_language": "ne-NP",
        "voice_autospeak": False,
    }
    updated = store.update_settings({
        "voice_language": "en-US",
        "voice_autospeak": True,
    })
    assert updated["voice_language"] == "en-US"
    assert updated["voice_autospeak"] is True
    assert LocalStateStore(tmp_path / "state.sqlite3").get_settings() == updated


def test_settings_reject_unknown_keys_and_invalid_values(tmp_path):
    store = LocalStateStore(tmp_path / "state.sqlite3")
    with pytest.raises(ValueError):
        store.update_settings({"ollama_url": "http://example.com"})
    with pytest.raises(ValueError):
        store.update_settings({"voice_autospeak": "yes"})
    with pytest.raises(ValueError):
        store.update_settings({"voice_language": "xx-XX"})


def test_audit_events_are_bounded_and_newest_first(tmp_path):
    store = LocalStateStore(tmp_path / "state.sqlite3")
    store.add_audit_event("tool.calc", "Calculator command", "success")
    store.add_audit_event("tool.search", "Web search command", "error")
    events = store.list_audit_events()
    assert len(events) == 2
    assert events[0]["event_type"] == "tool.search"
    assert events[1]["outcome"] == "success"
    with pytest.raises(ValueError):
        store.add_audit_event("invalid event", "x")
    with pytest.raises(ValueError):
        store.add_audit_event("tool.delete", "x", "pending")
