
from typing import Literal

from pydantic import BaseModel, ConfigDict

Tag = Literal[
    "woodworking",
    "electronics",
    "3d_printing",
    "laser_cutting",
    "textiles",
    "metalwork",
    "software",
    "repair"
]

class StrictModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

class SuggestedArea(StrictModel):
    area_id: str
    reason: str

class Evidence(StrictModel):
    field: Literal["experience", "project_idea"]
    quote: str

class Draft(StrictModel):
    application_id: str
    tags: list[Tag]
    summary: str
    suggested_areas: list[SuggestedArea]
    evidence: list[Evidence]
    questions_for_staff: list[str]
    needs_review: bool
    review_reasons: list[str]
    drafted_by: str
    model: str