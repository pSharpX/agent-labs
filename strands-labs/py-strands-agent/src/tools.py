from datetime import datetime, timezone
from strands import tool

import os
import serpapi
import sympy as sp

client = serpapi.Client(api_key=os.environ["SERPAPI_API_KEY"])
top_k = int(os.environ["SERPAPI_TOP_K"])


@tool
def search(query: str, k: int=top_k) -> list[str]:
    """Search the web and return URLs from the most relevant organic results.

    Args:
        query: Search query used to retrieve relevant web pages.
        k: Maximum number of result URLs to return.

    Returns:
        A list of URLs corresponding to organic search results.
    """
    res = client.search(q=query, engine="google", hl="en", gl="us")
    results = res["organic_results"] if len(res["organic_results"]) <= k else res["organic_results"][:k]
    return [ item["link"] for item in results]

@tool
def current_time() -> str:
    """
    Get the current date and time in UTC.

    Returns:
        str: The current UTC date and time formatted as an ISO 8601 string,
             including timezone information.
    """
    return datetime.now(timezone.utc).isoformat()

@tool
def calculator(expression: str) -> str:
    """
    Evaluate or simplify a mathematical expression using SymPy.

    Supports arithmetic, powers, square roots, trigonometric
    functions, logarithms, symbolic expressions, derivatives,
    integrals, and equation solving.

    Args:
        expression: Mathematical expression to evaluate.
            Examples:
                - "25 * (10 + 5)"
                - "sqrt(144)"
                - "simplify((x**2 - 1)/(x - 1))"
                - "diff(x**3 + 2*x, x)"
                - "integrate(x**2, x)"
                - "solve(x**2 - 9, x)"

    Returns:
        str: The computed mathematical result or an error message.
    """
    try:
        allowed_functions = {
            "sqrt": sp.sqrt,
            "sin": sp.sin,
            "cos": sp.cos,
            "tan": sp.tan,
            "asin": sp.asin,
            "acos": sp.acos,
            "atan": sp.atan,
            "log": sp.log,
            "ln": sp.log,
            "exp": sp.exp,
            "abs": sp.Abs,
            "pi": sp.pi,
            "E": sp.E,
            "oo": sp.oo,
            "simplify": sp.simplify,
            "expand": sp.expand,
            "factor": sp.factor,
            "diff": sp.diff,
            "integrate": sp.integrate,
            "solve": sp.solve,
            "limit": sp.limit,
            "symbols": sp.symbols,
        }

        result = sp.sympify(expression, locals=allowed_functions, evaluate=True)

        return str(result)

    except Exception as exc:
        return f"Calculation error: {type(exc).__name__}: {exc}"
