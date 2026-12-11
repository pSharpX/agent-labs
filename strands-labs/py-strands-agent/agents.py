import asyncio
from datetime import datetime, timezone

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

class GenericAgent:
    def __init__(self, settings: BaseModelSettings):
        self._settings = settings
        self._provider_resolver = ProviderResolver(ModelProvider(self._settings.provider))
        self._model = self._provider_resolver.resolve(self._settings)
        self._agent: Agent = Agent(
            model=self._model,
            system_prompt="""
            # Role
            You're a helpful assistant good at math that can calculate people ages and provide accurate and factual answers by researching on the internet
            
            # Tools
            - `current_date`: Use this tool to get current date and time
            - `shell`: Use this tool to calculate math expressions
            - `search`: Use this tool to search on the internet for accurate and factual information
            
            # Instructions
            - Think through the problem step by step before answering. Analyze the query, consider alternative approaches, and verify your reasoning.
            - Provide only the final answer with a concise explanation, key assumptions, and conclusions. Do not reveal your internal chain of thought.
            """,
            agent_id="dummy-agent-id",
            name="dummy-agent",
            tools=[
                shell,
                current_time
            ],
            load_tools_from_directory=False,
        )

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

