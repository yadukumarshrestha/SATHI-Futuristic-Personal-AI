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
    assert "अज्ञात command" in run_command("/shutdown")


def test_normal_message_is_not_a_tool():
    assert run_command("नमस्ते SATHI") is None
