"""Small allowlisted registry for safe, local SATHI commands."""
import ast
import operator
from datetime import datetime


class ToolError(ValueError):
    """Raised when a tool command is invalid or unsafe."""


_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _calculate(expression: str):
    if not expression or len(expression) > 120:
        raise ToolError("Enter a short arithmetic expression (up to 120 characters).")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ToolError("That is not a valid arithmetic expression.") from exc

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 8:
                raise ToolError("Powers are limited to an exponent between -8 and 8.")
            result = _ALLOWED_OPERATORS[type(node.op)](left, right)
            if isinstance(result, (int, float)) and abs(result) > 1e100:
                raise ToolError("The result is too large.")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](evaluate(node.operand))
        raise ToolError("Only basic arithmetic is supported. Python code is not executed.")

    try:
        result = evaluate(tree)
    except ZeroDivisionError as exc:
        raise ToolError("Division by zero is not allowed.") from exc
    if isinstance(result, float) and result.is_integer():
        return int(result)
    return result


def run_command(message: str):
    """Run an explicitly invoked allowlisted command; return None for normal chat."""
    command, _, argument = message.strip().partition(" ")
    command = command.lower()
    if command == "/help":
        return ("SATHI safe commands:\\n"
                "/time — show your computer's local date and time\\n"
                "/calc 12 * (5 + 3) — calculate basic arithmetic\\n"
                "/help — show this help\\n"
                "Other messages are sent to your configured local AI model.")
    if command == "/time":
        now = datetime.now().astimezone()
        return "तपाईंको कम्प्युटरको स्थानीय समय: " + now.strftime("%Y-%m-%d %H:%M:%S %Z")
    if command == "/calc":
        try:
            return "उत्तर: " + str(_calculate(argument.strip()))
        except ToolError as exc:
            return "गणना गर्न सकिएन: " + str(exc)
    if command.startswith("/"):
        return "अज्ञात command। उपलब्ध command हेर्न /help लेख्नुहोस्।"
    return None
