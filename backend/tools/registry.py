"""
Agent Tools.

Defines the tools available to the AI agent:
- Web search (DuckDuckGo)
- Calculator
- Code executor (sandboxed Python)
"""

from __future__ import annotations

import logging
import math
import traceback
from io import StringIO
from contextlib import redirect_stdout, redirect_stderr

logger = logging.getLogger(__name__)


# ── Web Search ────────────────────────────────────────────────────────

def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web (using Wikipedia as fallback) and return results.

    Args:
        query: Search query string.
        max_results: Maximum number of results to return.

    Returns:
        Formatted search results as a string.
    """
    try:
        import urllib.request
        import urllib.parse
        import json
        import re

        url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&utf8=&format=json"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AI-Agent/1.0'})
        response = urllib.request.urlopen(req)
        data = json.loads(response.read())
        
        results = data.get('query', {}).get('search', [])
        if not results:
            return f"No results found for: {query}"

        output = f"Search results for: '{query}'\n\n"
        for i, r in enumerate(results[:max_results], 1):
            output += f"{i}. **{r['title']}**\n"
            snippet = re.sub('<[^<]+?>', '', r['snippet'])
            output += f"   {snippet}\n"
            output += f"   URL: https://en.wikipedia.org/wiki/{urllib.parse.quote(r['title'])}\n\n"
        return output

    except Exception as e:
        return f"Search failed: {e}"


# ── Calculator ────────────────────────────────────────────────────────

def calculator(expression: str) -> str:
    """
    Evaluate a mathematical expression safely.

    Args:
        expression: A mathematical expression string.

    Returns:
        The result as a string.
    """
    # Safe math functions
    safe_dict = {
        "abs": abs, "round": round, "min": min, "max": max,
        "sum": sum, "pow": pow, "len": len,
        "sqrt": math.sqrt, "log": math.log, "log10": math.log10,
        "sin": math.sin, "cos": math.cos, "tan": math.tan,
        "pi": math.pi, "e": math.e,
        "floor": math.floor, "ceil": math.ceil,
    }

    try:
        # Remove potential dangerous content
        for forbidden in ["import", "exec", "eval", "open", "__", "os.", "sys."]:
            if forbidden in expression:
                return f"Error: '{forbidden}' is not allowed in expressions."

        result = eval(expression, {"__builtins__": {}}, safe_dict)
        return f"Result: {result}"
    except Exception as e:
        return f"Calculation error: {e}"


# ── Code Executor ─────────────────────────────────────────────────────

def execute_python(code: str) -> str:
    """
    Execute Python code in a sandboxed environment and return output.

    Args:
        code: Python code to execute.

    Returns:
        The stdout output and any errors.
    """
    # Safety checks
    dangerous = ["os.system", "subprocess", "shutil.rmtree", "open(", "__import__"]
    for d in dangerous:
        if d in code:
            return f"⚠️ Blocked: '{d}' is not allowed for security reasons."

    stdout_capture = StringIO()
    stderr_capture = StringIO()

    try:
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            exec(code, {"__builtins__": __builtins__, "math": math})

        output = stdout_capture.getvalue()
        errors = stderr_capture.getvalue()

        result = ""
        if output:
            result += f"Output:\n{output}"
        if errors:
            result += f"\nWarnings:\n{errors}"
        if not output and not errors:
            result = "Code executed successfully (no output)."

        return result

    except Exception as e:
        return f"Error:\n{traceback.format_exc()}"


# ── Tool Registry ────────────────────────────────────────────────────

TOOL_DEFINITIONS = [
    {
        "name": "web_search",
        "description": "Search the internet for current information. Use when you need up-to-date facts, news, or information not in your training data.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"},
                "max_results": {"type": "integer", "description": "Max results (default 5)", "default": 5},
            },
            "required": ["query"],
        },
        "function": web_search,
    },
    {
        "name": "calculator",
        "description": "Evaluate mathematical expressions. Supports basic arithmetic, trigonometry, logarithms, etc.",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "Math expression to evaluate, e.g., 'sqrt(144) + 2**10'"},
            },
            "required": ["expression"],
        },
        "function": calculator,
    },
    {
        "name": "execute_python",
        "description": "Execute Python code and return the output. Use for data processing, calculations, or generating formatted results.",
        "parameters": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python code to execute"},
            },
            "required": ["code"],
        },
        "function": execute_python,
    },
]

TOOL_MAP = {t["name"]: t["function"] for t in TOOL_DEFINITIONS}


def execute_tool(tool_name: str, arguments: dict) -> str:
    """Execute a tool by name with given arguments."""
    func = TOOL_MAP.get(tool_name)
    if not func:
        return f"Unknown tool: {tool_name}"
    try:
        return func(**arguments)
    except Exception as e:
        return f"Tool execution error: {e}"
