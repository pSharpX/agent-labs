import asyncio

from rich import print
from strands import Agent
from strands.vended_tools import file_editor, write, http_request, web_fetch

from agent_factory import ProviderResolver
from config import init_langfuse_client
from src.schemas.tourist_advisor.v1_discovery import DiscoveryOutput
from settings import BaseModelSettings, ModelProvider
from sysprompts import load_tourist_advisor_prompt
from src.tools import current_time, search


class StructuredOutputAgent:
    """
    Provides a Strands agent with support for generating structured outputs using predefined schemas.
    """
    def __init__(self, settings: BaseModelSettings):
        init_langfuse_client()
        self._settings = settings
        self._provider_resolver = ProviderResolver(ModelProvider(self._settings.provider))
        self._model = self._provider_resolver.resolve(self._settings)
        self._agent: Agent = Agent(
            model=self._model,
            system_prompt=load_tourist_advisor_prompt(
                response_schema=DiscoveryOutput.model_json_schema()
            ),
            agent_id="tourist-advisor-agent-id",
            name="tourist-advisor-agent",
            tools=[
                search,
                current_time,
                http_request,
                web_fetch,
                #file_editor,
                #write
            ],
            load_tools_from_directory=True,
            structured_output_model=DiscoveryOutput,
        )
        if self._settings.verbose:
            print(f"ModelInfo => {self._model.model_info}")
            print(f"ContextWindowLimit => {self._model.context_window_limit}")
            print(f"ModelConfig => {self._model.get_config()}")

    async def _chat(self, query: str) -> str:
        return await self._agent.invoke_async(prompt=query)

    async def initialize(self):
        print("Ask your question: ")
        while True:
            question = input()
            if question == "c":
                break
            answer = await self._chat(question)
            print(answer)


model_settings = BaseModelSettings()
main_chat = StructuredOutputAgent(settings=model_settings)

if __name__ == '__main__':
    asyncio.run(main_chat.initialize())
