from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


SlotKind = Literal["image", "copy"]
SlotStatus = Literal["missing", "rejected", "passed"]


class SlotRule(BaseModel):
    slot_id: str
    section_folder: str
    section_label: str
    title: str
    canonical_name: str
    kind: SlotKind
    required: bool = True
    description: str = ""
    # Image constraints
    allowed_formats: list[str] = Field(default_factory=lambda: ["png", "jpg", "webp"])
    min_width: int | None = None
    min_height: int | None = None
    target_ratio: float | None = None
    ratio_label: str | None = None
    ratio_tolerance: float = 0.12
    max_size_kb: int = 2048
    # Copy constraints
    min_chars: int = 2
    max_chars: int = 120


class SlotSubmission(BaseModel):
    slot_id: str
    status: SlotStatus = "missing"
    submitted_at: str | None = None
    original_filename: str | None = None
    actual_format: str | None = None
    width: int | None = None
    height: int | None = None
    size_bytes: int | None = None
    sha256: str | None = None
    copy_text: str | None = None
    char_count: int | None = None
    issues: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class RejectionLogEntry(BaseModel):
    timestamp: str
    slot_id: str
    slot_title: str
    submitted_name: str
    reasons: list[str]


class ProjectSummary(BaseModel):
    total_slots: int
    required_slots: int
    passed_slots: int
    passed_required: int
    rejected_slots: int
    missing_slots: int
    readiness_percent: int
    balanced: bool


class ProjectState(BaseModel):
    project_id: str
    title: str
    client_name: str
    template_type: str
    access_code: str
    created_at: str
    spec_hash: str
    slots: list[SlotRule]
    submissions: dict[str, SlotSubmission]
    rejection_history: list[RejectionLogEntry]
    summary: ProjectSummary
    is_unlocked: bool = False
    unlocked_order_no: str | None = None
    unlocked_plan: str | None = None
    price_project_pack_fen: int
    price_studio_pass_fen: int


class CreateProjectRequest(BaseModel):
    title: str = Field(min_length=2, max_length=80)
    client_name: str = Field(min_length=1, max_length=60)
    preset: Literal["saas_landing", "ecommerce_brand", "minimal_portfolio"] = "saas_landing"


class CopySubmitRequest(BaseModel):
    text: str
    access_code: str | None = None


class UpdateSlotsRequest(BaseModel):
    slots: list[SlotRule]


class CheckoutRequest(BaseModel):
    project_id: str
    plan_type: Literal["project_pack", "studio_pass"] = "project_pack"
