from sathi.tools.registry import run_command


def test_calculator_basic_expression():
    assert run_command("/calc 12 * (5 + 3)") == "उत्तर: 96"


def test_calculator_rejects_python_code():
    result = run_command("/calc __import__('os').system('whoami')")
    assert "Only basic arithmetic" in result


def test_calculator_handles_division_by_zero():
    assert "Division by zero" in run_command("/calc 5 / 0")


def test_help_and_unknown_command():
    assert "/calc" in run_command("/help")
    assert "/search" in run_command("/help")
    assert "अज्ञात command" in run_command("/shutdown")


def test_normal_message_is_not_a_tool():
    assert run_command("नमस्ते SATHI") is None


def test_memory_commands_save_list_and_forget(tmp_path):
    from sathi.memory.store import MemoryStore

    store = MemoryStore(tmp_path / "commands.sqlite3")
    saved = run_command("/remember preference: prefers Nepali", store)
    assert "सुरक्षित भयो" in saved
    listed = run_command("/memories", store)
    assert "prefers Nepali" in listed
    memory_id = store.list_memories()[0]["id"]
    assert "हटाइयो" in run_command(f"/forget {memory_id}", store)
    assert store.list_memories() == []


def test_memory_command_requires_category_and_content(tmp_path):
    from sathi.memory.store import MemoryStore

    store = MemoryStore(tmp_path / "commands.sqlite3")
    assert "ढाँचा" in run_command("/remember incomplete", store)
    assert "password" in run_command("/remember password: abc123", store)
