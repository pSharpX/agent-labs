import asyncio
import sympy as sp

from datetime import datetime, timezone
from rich import print

from agent_factory import ProviderResolver
from settings import BaseModelSettings, ModelProvider
from strands import Agent, tool
from strands.vended_tools.shell import shell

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

        result = sp.sympify(
            expression,
            locals=allowed_functions,
            evaluate=True,
        )

        return str(result)

    except Exception as exc:
        return f"Calculation error: {type(exc).__name__}: {exc}"

class GenericAgent:
    def __init__(self, settings: BaseModelSettings):
        self._settings = settings
        self._provider_resolver = ProviderResolver(ModelProvider(self._settings.provider))
        self._model = self._provider_resolver.resolve(self._settings)
        self._agent: Agent = Agent(
            model=self._model,
            system_prompt="""
            # Role
            You're a helpful assistant that can compute mathematical expressions and provide accurate and factual answers using available tools
            
            # Tools
            - `current_date`: Use this tool to get current date and time
            - `calculator`: Use this tool to compute mathematical expressions 
            - `search`: Use this tool to search on the internet for accurate and factual information
            
            # Instructions
            - Think through the problem step by step before answering. Analyze the query and verify your reasoning.
            - Provide only the final answer with a concise explanation and conclusions. Do not reveal your internal chain of thought.
            - Never make assumptions
            """,
            agent_id="dummy-agent-id",
            name="dummy-agent",
            tools=[
                current_time,
                calculator,
            ],
            load_tools_from_directory=False,
        )
        if self._settings.verbose:
            print(f"ModelInfo => {self._model.model_info}")
            print(f"ContextWindowLimit => {self._model.context_window_limit}")
            print(f"ModelConfig => {self._model.get_config()}")

    async def _chat(self, query: str) -> str:
        return await self._agent.invoke_async(prompt=query)

    async def initialize(self):
        print("Ask your question: ")
        question = input()
        answer = await self._chat(question)
        print(answer)

model_settings = BaseModelSettings()
main_chat = GenericAgent(settings=model_settings)

if __name__ == '__main__':
    asyncio.run(main_chat.initialize())

