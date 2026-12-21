
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Schema(BaseModel):
    """Base model for all travel advisor schemas."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )


class InformationStatus(StrEnum):
    VERIFIED = "verified"
    ESTIMATED = "estimated"
    UNCONFIRMED = "unconfirmed"
    UNAVAILABLE = "unavailable"


class ReferenceType(StrEnum):
    OFFICIAL = "official"
    GOVERNMENT = "government"
    BOOKING_PLATFORM = "booking_platform"
    TOURISM = "tourism"
    NEWS = "news"
    OTHER = "other"


class SourceReference(Schema):
    """Reference supporting a factual statement."""

    title: str
    url: HttpUrl
    publisher: str | None = None
    source_type: ReferenceType = ReferenceType.OTHER
    accessed_at: datetime
    supports: list[str] = Field(default_factory=list)


class Money(Schema):
    """Monetary amount with an explicit currency."""

    amount: Decimal = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    status: InformationStatus = InformationStatus.ESTIMATED
    references: list[SourceReference] = Field(default_factory=list)


class TravelDates(Schema):
    """Customer's preferred travel period."""

    start_date: date | None = None
    end_date: date | None = None
    flexible: bool = False
    preferred_period: str | None = None


class TravelerGroup(Schema):
    adults: int = Field(ge=1)
    children: int = Field(default=0, ge=0)
    children_ages: list[int] = Field(default_factory=list)

    @property
    def total_travelers(self) -> int:
        return self.adults + self.children


class CustomerPreferences(Schema):
    """Customer preferences collected during discovery."""

    departure_city: str | None = None
    departure_country: str | None = None
    preferred_destinations: list[str] = Field(default_factory=list)
    travel_dates: TravelDates | None = None
    trip_duration_days: int | None = Field(default=None, gt=0)
    travelers: TravelerGroup | None = None

    total_budget: Money | None = None
    budget_per_person: bool | None = None

    travel_style: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    preferred_climate: list[str] = Field(default_factory=list)
    destination_types: list[str] = Field(default_factory=list)

    accommodation_preferences: list[str] = Field(default_factory=list)
    transportation_preferences: list[str] = Field(default_factory=list)
    dietary_requirements: list[str] = Field(default_factory=list)
    accessibility_requirements: list[str] = Field(default_factory=list)

    nationality: str | None = None
    additional_requirements: list[str] = Field(default_factory=list)


class PlaceSummary(Schema):
    """Tourist attraction or place of interest."""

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


class DestinationCore(Schema):
    """Base destination information."""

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


class ResearchMetadata(Schema):
    """Metadata describing the research process."""

    research_date: datetime
    search_scope: str | None = None
    limitations: list[str] = Field(default_factory=list)
    sources: list[SourceReference] = Field(default_factory=list)
