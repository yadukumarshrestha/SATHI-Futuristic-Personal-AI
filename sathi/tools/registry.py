"""Allowlisted local commands for SATHI; no shell or arbitrary code execution."""
import ast
import operator
from datetime import datetime

from .web_search import SearchError, search_web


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


def run_command(message: str, memory_store=None, web_searcher=None):
    """Run an explicitly invoked allowlisted command; return None for normal chat."""
    command, _, argument = message.strip().partition(" ")
    command = command.lower()
    if command == "/help":
        return ("SATHI commands:\\n"
                "/time — show your computer's local date and time\\n"
                "/calc 12 * (5 + 3) — calculate basic arithmetic\\n"
                "/search Nepal latest news — search the web\\n"
                "/remember preference: prefers Nepali replies — save a memory\\n"
                "/memories — list saved memories\\n"
                "/memory-search Nepali — search saved memories\\n"
                "/memory-update 3: new detail — update a saved memory\\n"
                "/forget 3 — delete memory with ID 3\\n"
                "/help — show this help\\n"
                "Never save passwords, API keys, tokens, or secrets.")
    if command == "/time":
        now = datetime.now().astimezone()
        return "तपाईंको कम्प्युटरको स्थानीय समय: " + now.strftime("%Y-%m-%d %H:%M:%S %Z")
    if command == "/calc":
        try:
            return "उत्तर: " + str(_calculate(argument.strip()))
        except ToolError as exc:
            return "गणना गर्न सकिएन: " + str(exc)
    if command == "/search":
        if not argument.strip():
            return "ढाँचा: /search खोज्नुपर्ने विषय"
        try:
            results = (web_searcher or search_web)(argument.strip())
            lines = [f'वेब खोज: "{argument.strip()}"']
            for index, item in enumerate(results, 1):
                lines.append(f"{index}. {item['title']}")
                lines.append(f"   {item['url']}")
                if item.get("snippet"):
                    lines.append(f"   {item['snippet']}")
            lines.append("नोट: यी खोज नतिजाका snippets हुन्; महत्वपूर्ण तथ्य मूल स्रोतमा जाँच गर्नुहोस्।")
            return "\\n".join(lines)
        except SearchError as exc:
            return "वेब खोज गर्न सकिएन: " + str(exc)
    if command == "/remember":
        if memory_store is None:
            return "Memory service उपलब्ध छैन।"
        category, separator, content = argument.partition(":")
        if not separator:
            return "ढाँचा: /remember category: जानकारी"
        try:
            memory_id = memory_store.save_memory(category, content)
            return f"Memory #{memory_id} सुरक्षित भयो। हटाउन /forget {memory_id} प्रयोग गर्नुहोस्।"
        except ValueError as exc:
            return "Memory सुरक्षित गर्न सकिएन: " + str(exc)
    if command == "/memories":
        if memory_store is None:
            return "Memory service उपलब्ध छैन।"
        entries = memory_store.list_memories()
        if not entries:
            return "अहिलेसम्म कुनै Memory सुरक्षित गरिएको छैन।"
        return "तपाईंका सुरक्षित Memories:\\n" + "\\n".join(
            f"#{item['id']} [{item['category']}] {item['content']}" for item in entries
        )
    if command == "/memory-search":
        if memory_store is None:
            return "Memory service उपलब्ध छैन।"
        try:
            entries = memory_store.search_memories(argument)
        except ValueError as exc:
            return "खोज्न सकिएन: " + str(exc)
        if not entries:
            return "त्यो शब्दसँग मिल्ने Memory भेटिएन।"
        return "खोजिएका Memories:\\n" + "\\n".join(
            f"#{item['id']} [{item['category']}] {item['content']}" for item in entries
        )
    if command == "/memory-update":
        if memory_store is None:
            return "Memory service उपलब्ध छैन।"
        memory_id_text, separator, content = argument.partition(":")
        try:
            memory_id = int(memory_id_text.strip())
        except ValueError:
            return "ढाँचा: /memory-update ID: नयाँ जानकारी"
        if not separator or memory_id <= 0:
            return "ढाँचा: /memory-update ID: नयाँ जानकारी"
        try:
            updated = memory_store.update_memory(memory_id, content)
        except ValueError as exc:
            return "Memory update गर्न सकिएन: " + str(exc)
        return f"Memory #{memory_id} update भयो।" if updated else f"Memory #{memory_id} भेटिएन।"
    if command == "/forget":
        if memory_store is None:
            return "Memory service उपलब्ध छैन।"
        try:
            memory_id = int(argument.strip())
        except ValueError:
            return "ढाँचा: /forget MEMORY_ID (उदाहरण: /forget 3)"
        if memory_id <= 0:
            return "Memory ID सकारात्मक संख्या हुनुपर्छ।"
        if memory_store.delete_memory(memory_id):
            return f"Memory #{memory_id} हटाइयो।"
        return f"Memory #{memory_id} भेटिएन।"
    if command.startswith("/"):
        return "अज्ञात command। उपलब्ध command हेर्न /help लेख्नुहोस्।"
    return None
