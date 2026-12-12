from settings import ModelProvider, BaseModelSettings
from strands.models.model import Model
from strands.models.anthropic import AnthropicModel
from strands.models.gemini import GeminiModel
from strands.models.ollama import OllamaModel
from strands.models.openai import OpenAIModel

class ProviderResolver:
    def __init__(self, provider: ModelProvider):
        self.model_provider = provider

    def resolve(self, config: BaseModelSettings) -> Model:
        if self.model_provider is ModelProvider.ANTHROPIC:
            return AnthropicModel(
                model_id=config.model_name,
                max_tokens=config.max_tokens,
                params={
                    'temperature': config.temperature
                },
                client_args={
                    "default_headers": {
                        "anthropic-version": "2023-06-01"
                    }
                },
            )
        elif self.model_provider is ModelProvider.OLLAMA:
            return OllamaModel(
                host=config.host,
                model_id=config.model_name,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        elif self.model_provider is ModelProvider.GEMINI:
            return GeminiModel(
                model_id=config.model_name,
                params={
                    "max_output_tokens": config.max_tokens,
                    'temperature': config.temperature
                }
            )
        return OpenAIModel(
            model_id=config.model_name,
            params={
                "max_completion_tokens": config.max_tokens,
                'temperature': config.temperature
            }
        )
