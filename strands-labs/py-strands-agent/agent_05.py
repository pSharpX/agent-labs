import asyncio

from rich import print
from strands import Agent
from strands.agent import AgentResult
from strands.session import SnapshotSessionManager
from strands.vended_tools import http_request

from agent_base import AbstractAgent
from agent_factory import ProviderResolver
from settings import BaseModelSettings, ModelProvider, StorageProvider, StorageSettings
from src.tools import current_time
from storage_factory import StorageResolver
from sysprompts import load_english_tutor_prompt


class PersistentSessionBackedAgent(AbstractAgent):
    """
    Provides a Strands agent with Persistent Session enabled.
    """
    def __init__(
            self,
            model_settings: BaseModelSettings,
            storage_settings: StorageSettings,
            session_id: str
    ):
        self._model_settings = model_settings
        self._storage_settings = storage_settings
        self._provider_resolver = ProviderResolver(ModelProvider(self._model_settings.provider))
        self._storage_resolver = StorageResolver(StorageProvider(self._storage_settings.provider))
        self._model = self._provider_resolver.resolve(self._model_settings)
        self._storage = self._storage_resolver.resolve(self._storage_settings)
        self._session = SnapshotSessionManager(
            session_id=session_id,
        )
        self._agent: Agent = Agent(
            model=self._model,
            system_prompt=load_english_tutor_prompt(),
            agent_id="persistent--session-backed-agent-id",
            name="persistent-session-backed-agent",
            tools=[
                current_time,
                http_request,
            ],
            load_tools_from_directory=True,
            storage=self._storage,
            session_manager=self._session,
        )
        super().__init__(self._model_settings, self._model, self._agent)

    async def _chat(self, query: str):
        result: AgentResult = await self._agent.invoke_async(prompt=query)
        return result

    async def initialize(self):
        print("Ask your question: ")
        while True:
            question = input()
            if question == "c":
                break
            answer = await self._chat(question)
            print(answer)


current_session_id = "local-test-session-id"
agent_model_settings = BaseModelSettings()
agent_storage_settings = StorageSettings()
main_chat = PersistentSessionBackedAgent(
    session_id=current_session_id,
    model_settings=agent_model_settings,
    storage_settings=agent_storage_settings,
)


if __name__ == '__main__':
    asyncio.run(main_chat.initialize())
