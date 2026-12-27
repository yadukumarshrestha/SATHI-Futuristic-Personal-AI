from sathi.memory.store import MemoryStore


def test_memory_round_trip(tmp_path):
    store = MemoryStore(tmp_path / "test.sqlite3")
    store.add_message("user", "Namaste SATHI")
    store.add_message("assistant", "Namaste!")
    assert store.recent_messages() == [
        {"role": "user", "content": "Namaste SATHI"},
        {"role": "assistant", "content": "Namaste!"},
    ]


def test_memory_rejects_invalid_role(tmp_path):
    store = MemoryStore(tmp_path / "test.sqlite3")
    try:
        store.add_message("system", "not allowed")
        assert False, "Expected ValueError"
    except ValueError:
        pass
