from rich import print
from strands import Agent

from config import init_langfuse_client
from settings import BaseModelSettings


class AbstractAgent:
    """
    Provides a base agent with support for initializing langfuse integration and debugging.
    """
    def __init__(self, settings: BaseModelSettings, model, agent: Agent):
        init_langfuse_client()
        self._model_settings = settings
        self._model = model
        self._agent: Agent = agent
        if self._model_settings.verbose:
            print(f"ModelInfo => {self._model.model_info}")
            print(f"ContextWindowLimit => {self._model.context_window_limit}")
            print(f"ModelConfig => {self._model.get_config()}")