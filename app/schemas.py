"""Data contracts: what Gemini must return, and what the API sends to the browser."""

from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class Source(StrEnum):
    """Which user input a fact was taken from."""

    TEXT = "text"
    VOICE = "voice"
    PHOTO = "photo"


class Urgency(StrEnum):
    ROUTINE = "routine"
    URGENT = "urgent"
    CRITICAL = "critical"

    @property
    def rank(self) -> int:
        return list(Urgency).index(self)


Short = Annotated[str, Field(min_length=1, max_length=300)]


class Fact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: Short
    source: Source


FactList = Annotated[list[Fact], Field(max_length=20)]
TextList = Annotated[list[Short], Field(max_length=10)]


class Extraction(BaseModel):
    """Strict schema Gemini fills in. Anything outside it is rejected."""

    model_config = ConfigDict(extra="forbid")

    patient: FactList = Field(description="Age, sex, pregnancy, weight: who the patient is.")
    symptoms: FactList = Field(description="What is happening now, in plain words.")
    conditions: FactList = Field(description="Known illnesses or history stated in the input.")
    medicines: FactList = Field(description="Medicine names and doses as written.")
    allergies: FactList
    timeline: FactList = Field(description="When things started or happened.")
    suggested_urgency: Urgency
    urgency_reason: Short
    extra_actions: TextList = Field(
        description="Safe, non-diagnostic first-aid steps specific to this situation."
    )
    unknowns: TextList = Field(description="Important facts that are missing.")
    follow_up_questions: TextList
    unreadable_inputs: list[Source] = Field(
        default_factory=list, description="Inputs that could not be read or understood."
    )


class RuleHit(BaseModel):
    rule_id: str
    label: str
    urgency: Urgency
    first_aid: str
    citation: str
    source: Source


class ActionCard(BaseModel):
    urgency: Urgency
    call_112: bool
    red_flags: list[RuleHit]
    actions: list[str]
    ai_actions: list[str]
    extraction: Extraction | None
    warnings: list[str]
    disclaimer: str = (
        "This is first-aid guidance, not a diagnosis. If in doubt, call 112 or see a doctor."
    )
