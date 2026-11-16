"""Safe, typed Pydantic models for the ATABA Public Demo API.

Strictly exposes presentation-safe fields: no raw filesystem paths, no private
reference data, and no cloud infrastructure secrets.
"""
from __future__ import annotations

from typing import Any, List, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """Health and project identity endpoint response."""
    model_config = ConfigDict(extra="forbid")

    status: str = Field(..., description="Service health status, e.g. 'ok'")
    project: str = Field("ATABA | عَتَبة", description="Official project identity")
    tagline_ar: str = Field("حين تجتاز البيانات شروط الإصدار.", description="Arabic tagline")
    tagline_en: str = Field("When data passes release criteria.", description="English tagline")
    version: str = Field("0.2.1", description="Application version")
    mode: str = Field("public_demo_readonly", description="Current operating mode")
    read_only: bool = Field(True, description="Strict read-only enforcement")
    cloud_calls_allowed: bool = Field(False, description="Whether cloud API calls are permitted")
    sdv_execution_allowed: bool = Field(False, description="Whether live SDV generation is permitted")


class RowCounts(BaseModel):
    """Row counts for the three synthetic tables."""
    model_config = ConfigDict(extra="forbid")

    customers: int = Field(..., ge=0)
    orders: int = Field(..., ge=0)
    order_items: int = Field(..., ge=0)
    total: int = Field(..., ge=0)


class RunSummary(BaseModel):
    """Summary of a verified demo run for catalog selection."""
    model_config = ConfigDict(extra="forbid")

    run_id: str
    decision: str
    lineage_status: str
    reasons: List[str]
    row_counts: RowCounts
    reference_parameters: Dict[str, Any]
    fidelity_per_table: Dict[str, Optional[float]]
    exact_match_rate: Optional[float]
    generated_at: Optional[str]
    is_featured: bool = False
    display_title: str


class RunsListResponse(BaseModel):
    """List of all available verified demo runs."""
    model_config = ConfigDict(extra="forbid")

    total: int
    featured_run_id: str
    runs: List[RunSummary]
    notice: str = Field(
        "All samples are pre-generated local SDV runs. No live generation is executed in public demo.",
        description="Public demo assurance notice",
    )


class CheckDetail(BaseModel):
    """Individual policy check evidence."""
    model_config = ConfigDict(extra="forbid")

    name: str
    status: str
    kind: str
    value: Any = None
    detail: str = ""


class TableSchemaInfo(BaseModel):
    """Schema overview for a synthetic table."""
    model_config = ConfigDict(extra="forbid")

    table_name: str
    primary_key: str
    columns: List[str]
    column_types: Dict[str, str]


class RunDetailResponse(BaseModel):
    """Detailed evaluation evidence and metadata for a specific run."""
    model_config = ConfigDict(extra="forbid")

    run_id: str
    evaluation_run_id: str
    decision: str
    reasons: List[str]
    lineage_status: str
    reference_parameters: Dict[str, Any]
    reference_hash: str
    candidate_content_hash: str
    policy_version: str
    policy_hash: str
    generator_version: str
    runtime_versions: dict[str, str]
    checks: List[CheckDetail]
    metrics: dict[str, Any]
    row_counts: RowCounts
    schemas: list[TableSchemaInfo]
    privacy_disclaimer: str
    data_limitation_note: str


class TableDataResponse(BaseModel):
    """Paginated tabular data records for safe preview."""
    model_config = ConfigDict(extra="forbid")

    run_id: str
    table_name: str
    total_rows: int
    limit: int
    offset: int
    columns: List[str]
    column_types: Dict[str, str]
    rows: list[dict[str, Any]]


class PolicyResponse(BaseModel):
    """Active release policy thresholds and cryptographic hash."""
    model_config = ConfigDict(extra="forbid")

    policy_id: str
    policy_version: str
    policy_hash: str
    quality: dict[str, Any]
    privacy: dict[str, Any]
    integrity: dict[str, Any]
    release: dict[str, Any]
