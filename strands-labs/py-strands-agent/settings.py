from enum import Enum
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class ModelProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    GEMINI = "google_genai"
    BEDROCK = "amazon_bedrock"

class StorageProvider(str, Enum):
    S3 = "s3"
    MONGODB = "mongodb"
    DYNAMODB = "dynamodb"
    FILE = "file"
    INMEMORY = "in_memory"

class BaseModelSettings(BaseSettings, case_sensitive=False):
    model_config = SettingsConfigDict(env_prefix="model_", env_file=".env", env_file_encoding="utf-8", extra="allow")

    provider: str = Field("openai", max_length=200, min_length=5)
    model_name: str = Field("gpt-3.5-turbo", alias="model_name", max_length=200, min_length=5)
    temperature: float = Field(0.2)
    max_tokens: int = Field(1000)
    verbose: bool = Field(False)
    host: str = Field("http://localhost:11434", alias="host", max_length=200, min_length=5)

    @field_validator('provider', mode='after')
    @classmethod
    def validate_provider(cls, value: str) -> str:
        is_valid = value in (member.value for member in ModelProvider)
        if not is_valid:
            raise ValueError('Invalid model provider value')
        return value


PROVIDER_REQUIRED_FIELDS: dict[StorageProvider, tuple[str, ...]] = {
    StorageProvider.MONGODB: ("mongo_uri", "database", "collection"),
    StorageProvider.S3: ("bucket_name", "region"),
    StorageProvider.DYNAMODB: ("collection", "region"),
}

class StorageSettings(BaseSettings, case_sensitive=False):
    model_config = SettingsConfigDict(env_prefix="storage_", env_file=".env", env_file_encoding="utf-8", extra="allow")

    provider: StorageProvider = Field(StorageProvider.INMEMORY)
    base_dir: str = Field("./sessions/")

    bucket_name: str | None = Field(default=None, max_length=100, min_length=3)
    prefix: str = Field("", max_length=100)
    region: str | None = Field(default=None, max_length=50, min_length=3)

    mongo_uri: str | None = Field(default=None, max_length=200, min_length=5)
    database: str | None = Field(default=None, max_length=50, min_length=3)
    collection: str | None = Field(default=None, max_length=50, min_length=3)

    @model_validator(mode='after')
    def validate_provider(self) -> StorageSettings:
        required_fields = PROVIDER_REQUIRED_FIELDS.get(self.provider, ())
        for field_name in required_fields:
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(
                    f"{field_name} cannot be empty when provider is {self.provider.value}"
                )

        return self
