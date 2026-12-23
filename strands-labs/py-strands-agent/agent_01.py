import asyncio

from rich import print
from strands import Agent
from src.tools import current_time, calculator

from agent_factory import ProviderResolver
from settings import BaseModelSettings, ModelProvider
from src.tools import search


class GenericAgent:
    """
    Provides a unified Strands agent interface supporting multiple LLM providers.
    """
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
            - `search`: Use this tool to search the internet for accurate and factual information
            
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
                search,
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

