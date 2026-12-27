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
    for category, content in [
        ("password", "do-not-save-this"),
        ("note", "x" * 501),
        ("note", "api_key: abc123"),
        ("note", "access token = abc123"),
    ]:
        try:
            store.save_memory(category, content)
            assert False, "Expected ValueError"
        except ValueError:
            pass


def test_memory_update_and_search(tmp_path):
    store = MemoryStore(tmp_path / "test.sqlite3")
    memory_id = store.save_memory("preference", "Prefers English")
    assert store.update_memory(memory_id, "Prefers Nepali")
    assert store.get_memory(memory_id)["content"] == "Prefers Nepali"
    assert store.get_memory(memory_id)["updated_at"]
    assert store.search_memories("Nepali")[0]["id"] == memory_id
    assert store.search_memories("English") == []
    assert store.update_memory(999, "No such memory") is False


def test_memory_search_treats_wildcards_as_literal_text(tmp_path):
    store = MemoryStore(tmp_path / "test.sqlite3")
    matching_id = store.save_memory("note", "Uses 100% free tools")
    store.save_memory("note", "Uses free tools")

    # Percent is searched as a literal character, not as an SQL wildcard.
    results = store.search_memories("%")
    assert [item["id"] for item in results] == [matching_id]


def test_memory_validation_and_limit(tmp_path):
    store = MemoryStore(tmp_path / "test.sqlite3")
    for i in range(55):
        store.save_memory("note", f"note {i}")
    assert len(store.list_memories(1000)) == 50
    try:
        store.search_memories("")
        assert False, "Expected ValueError"
    except ValueError:
        pass
