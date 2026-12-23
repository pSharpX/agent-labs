import asyncio

from rich import print
from strands import Agent
from strands.vended_tools import shell

from agent_base import AbstractAgent
from agent_factory import ProviderResolver
from settings import BaseModelSettings, ModelProvider
from src.tools import current_time
from sysprompts import load_code_generator_prompt
from utils import display_code, adisplay_markdown


class StreamBasedAgent(AbstractAgent):
    """
    Provides a Strands agent with support for generating streaming-based outputs.
    """
    def __init__(self, settings: BaseModelSettings):
        self._settings = settings
        self._provider_resolver = ProviderResolver(ModelProvider(self._settings.provider))
        self._model = self._provider_resolver.resolve(self._settings)
        self._agent: Agent = Agent(
            model=self._model,
            system_prompt=load_code_generator_prompt(),
            agent_id="stream-based-agent-id",
            name="stream-based-agent",
            tools=[
                shell,
                current_time,
            ],
            load_tools_from_directory=True,
            callback_handler=None,
        )
        super().__init__(self._settings, self._model, self._agent)

    async def _chat(self, query: str):
        async for event in self._agent.stream_async(prompt=query):
             if "data" in event:
                 yield event["data"]

    async def initialize(self):
        print("Ask your question: ")
        while True:
            question = input()
            if question == "c":
                break
            await adisplay_markdown(self._chat(question))
            print()


model_settings = BaseModelSettings()
main_chat = StreamBasedAgent(settings=model_settings)

if __name__ == '__main__':
    asyncio.run(main_chat.initialize())
