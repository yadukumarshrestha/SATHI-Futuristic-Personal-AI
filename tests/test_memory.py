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


def test_user_memory_save_list_and_delete(tmp_path):
    store = MemoryStore(tmp_path / "test.sqlite3")
    memory_id = store.save_memory("preference", "Prefers Nepali replies")
    assert store.list_memories()[0]["id"] == memory_id
    assert "Prefers Nepali replies" in store.memory_context()
    assert store.delete_memory(memory_id) is True
    assert store.list_memories() == []


def test_user_memory_rejects_secrets_and_oversized_content(tmp_path):
    store = MemoryStore(tmp_path / "test.sqlite3")
    try:
        store.save_memory("password", "do-not-save-this")
        assert False, "Expected ValueError"
    except ValueError:
        pass
    try:
        store.save_memory("note", "x" * 501)
        assert False, "Expected ValueError"
    except ValueError:
        pass
