import asyncio
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import ConfigDict, BaseModel, Field, HttpUrl
from rich import print
from strands import Agent
from strands.agent import AgentResult
from strands.vended_tools import http_request, web_fetch

from agent_factory import ProviderResolver
from config import init_langfuse_client
from settings import BaseModelSettings, ModelProvider
from sysprompts import load_tourist_advisor_prompt
from src.tools import current_time, search


class ReferenceType(StrEnum):
    OFFICIAL = "official"
    GOVERNMENT = "government"
    BOOKING_PLATFORM = "booking_platform"
    TOURISM = "tourism"
    NEWS = "news"
    OTHER = "other"

class InformationStatus(StrEnum):
    VERIFIED = "verified"
    ESTIMATED = "estimated"
    UNCONFIRMED = "unconfirmed"
    UNAVAILABLE = "unavailable"

class SourceReference(BaseModel):
    """Reference supporting a factual statement."""
    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )

    title: str
    url: HttpUrl
    publisher: str | None = None
    source_type: ReferenceType = ReferenceType.OTHER
    accessed_at: datetime
    supports: list[str] = Field(default_factory=list)

class Money(BaseModel):
    """Monetary amount with an explicit currency."""
    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )

    amount: Decimal = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    status: InformationStatus = InformationStatus.ESTIMATED
    references: list[SourceReference] = Field(default_factory=list)

class PlaceSummary(BaseModel):
    """Tourist attraction or place of interest."""
    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )

    name: str
    description: str
    category: str
    city: str | None = None
    address: str | None = None
    estimated_duration_hours: Decimal | None = Field(
        default=None, gt=0
    )
    estimated_cost: Money | None = None
    references: list[SourceReference] = Field(default_factory=list)

class DestinationRecommendation(BaseModel):
    """Destination recommendation based on customer preferences."""
    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )

    city: str
    country: str
    description: str
    recommendation_score: int = Field(ge=0, le=100)
    matching_reasons: list[str] = Field(default_factory=list)
    advantages: list[str] = Field(default_factory=list)
    disadvantages: list[str] = Field(default_factory=list)
    attractions: list[PlaceSummary] = Field(default_factory=list)
    activities: list[PlaceSummary] = Field(default_factory=list)
    references: list[SourceReference] = Field(default_factory=list)
    recommendation_explanation: str
    suitability: str

class DestinationComparison(BaseModel):
    """Comparison between recommended destinations."""
    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )

    criteria: list[str]
    summary: str

class ResearchMetadata(BaseModel):
    """Metadata describing the research process."""
    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )

    research_date: datetime
    search_scope: str | None = None
    limitations: list[str] = Field(default_factory=list)
    sources: list[SourceReference] = Field(default_factory=list)

class AgentStructuredOutput(BaseModel):
    """V1 output: customer discovery and destination recommendations."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )

    destinations: list[DestinationRecommendation] = Field(
        default_factory=list
    )

    comparison: DestinationComparison | None = None
    final_recommendation: str | None = None
    research: ResearchMetadata | None = None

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
                response_schema=AgentStructuredOutput.model_json_schema()
            ),
            agent_id="structured-output-agent-id",
            name="structured-output-agent",
            tools=[
                search,
                current_time,
                http_request,
                web_fetch,
            ],
            load_tools_from_directory=True,
            structured_output_model=AgentStructuredOutput,
        )
        if self._settings.verbose:
            print(f"ModelInfo => {self._model.model_info}")
            print(f"ContextWindowLimit => {self._model.context_window_limit}")
            print(f"ModelConfig => {self._model.get_config()}")

    async def _chat(self, query: str) -> AgentResult:
        return await self._agent.invoke_async(prompt=query)

    async def initialize(self):
        print("Ask your question: ")
        while True:
            question = input()
            if question == "c":
                break
            answer: AgentResult = await self._chat(question)
            print(answer.structured_output)


model_settings = BaseModelSettings()
main_chat = StructuredOutputAgent(settings=model_settings)

if __name__ == '__main__':
    asyncio.run(main_chat.initialize())
