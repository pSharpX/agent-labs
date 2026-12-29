from rich import print
from strands import Agent
from strands.agent import AgentResult

from agent_base import AbstractAgent
from agent_factory import ProviderResolver
from settings import BaseModelSettings, ModelProvider
from src.tools import current_time
from sysprompts import load_invoice_extractor_prompt
from src.ui.chat_app import ChatApp


class MultiModalBasedAgent(AbstractAgent):
    """
    Provides a Strands agent with support for Multi-Modal inputs/outputs.
    """
    def __init__(self, settings: BaseModelSettings):
        self._settings = settings
        self._provider_resolver = ProviderResolver(ModelProvider(self._settings.provider))
        self._model = self._provider_resolver.resolve(self._settings)
        self._agent: Agent = Agent(
            model=self._model,
            system_prompt=load_invoice_extractor_prompt(),
            agent_id="multi-modal-based-agent-id",
            name="multi-modal-based-agent",
            tools=[
                current_time,
            ],
            load_tools_from_directory=True,
        )
        super().__init__(self._settings, self._model, self._agent)

    def unwrapped(self):
        return self._agent

    async def _chat(self, query: str):
        result: AgentResult = await self._agent.invoke_async(prompt=query)
        return result

    async def initialize(self):
        print("Ask your question: ")
        while True:
            question = input()
            if question == "c":
                break
            answer = self._chat(question)
            print(answer)


model_settings = BaseModelSettings()
main_chat = MultiModalBasedAgent(settings=model_settings)
chat_app = ChatApp(main_chat.unwrapped())

if __name__ == '__main__':
    #asyncio.run(main_chat.initialize())
    #asyncio.run(chat_app.run())
    chat_app.run()
