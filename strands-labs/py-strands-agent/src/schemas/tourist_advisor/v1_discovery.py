from pydantic import Field

from src.schemas.tourist_advisor.common import (
    CustomerPreferences,
    DestinationCore,
    ResearchMetadata,
    Schema,
)


class DestinationRecommendation(DestinationCore):
    """Destination recommendation based on customer preferences."""

    recommendation_explanation: str
    suitability: str


class DestinationComparison(Schema):
    """Comparison between recommended destinations."""

    criteria: list[str]
    summary: str


class DiscoveryOutput(Schema):
    """V1 output: customer discovery and destination recommendations."""

    preferences: CustomerPreferences

    missing_information: list[str] = Field(default_factory=list)
    clarification_questions: list[str] = Field(default_factory=list)

    discovery_complete: bool = False

    destinations: list[DestinationRecommendation] = Field(
        default_factory=list
    )

    comparison: DestinationComparison | None = None

    final_recommendation: str | None = None

    research: ResearchMetadata | None = None
