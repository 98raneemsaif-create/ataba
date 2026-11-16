"""Read-only service for the ATABA Public Demo API.

Encapsulates artifact discovery, validation against strict allowlists, and
safe data extraction without exposing raw filesystem paths or cloud calls.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

import pandas as pd

from gate.api.models import (
    CheckDetail,
    HealthResponse,
    PolicyResponse,
    RowCounts,
    RunDetailResponse,
    RunSummary,
    RunsListResponse,
    TableDataResponse,
    TableSchemaInfo,
)
from gate.policy import load_policy

# Allowed table keys matching the relational schema
ALLOWED_TABLES: frozenset[str] = frozenset({"customers", "orders", "order_items"})

# Safe alphanumeric run ID regex pattern
SAFE_RUN_ID_REGEX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{7,63}$")

# Pre-verified allowlist of pre-generated local demo runs
# Ordered chronologically; primary featured run highlighted for UI
FEATURED_RUN_ID = "demo-generation-20261114T222235-b3583a491235"

VERIFIED_RUN_ALLOWLIST: tuple[str, ...] = (
    "demo-generation-20261114T034157-bf13cf52e58c",
    "demo-generation-20261114T035837-cbe788299005",
    "demo-generation-20261114T041444-d97134dd2cd6",
    "demo-generation-20261114T041825-35fc480b2621",
    "demo-generation-20261114T042306-da578a451903",
    "demo-generation-20261114T043123-f48fc77f840a",
    "demo-generation-20261114T043439-49093ca76cb2",
    "demo-generation-20261114T045054-342ed48d7561",
    "demo-generation-20261114T180133-699c2bd22db0",
    "demo-generation-20261114T180240-920b128d83b2",
    "demo-generation-20261114T183359-155491f3ad2f",
    "demo-generation-20261114T194128-180619539fbd",
    "demo-generation-20261114T195135-698a69a509d1",
    "demo-generation-20261114T210949-a59c1ff93ce8",
    "demo-generation-20261114T211300-378e00e426a9",
    "demo-generation-20261114T222235-b3583a491235",
    "demo-generation-20261114T230104-6da25bb8c1a8",
    "demo-generation-20261115T015831-1379c6c4b224",
)

ALLOWLIST_SET = frozenset(VERIFIED_RUN_ALLOWLIST)


class DemoServiceError(Exception):
    """Base exception for demo service errors."""


class RunNotFoundError(DemoServiceError):
    """Requested run ID is not found or not allowlisted."""


class TableNotFoundError(DemoServiceError):
    """Requested table name is invalid or table file missing."""


class ArtifactReadError(DemoServiceError):
    """Artifact could not be parsed safely."""


class DemoService:
    """Read-only data access service for public presentation artifacts."""

    def __init__(
        self,
        artifacts_root: Path | str | None = None,
        policy_path: Path | str | None = None,
    ) -> None:
        # Default paths relative to synthetic-release-gate project root
        repo_root = Path(__file__).resolve().parent.parent.parent.parent
        self.artifacts_root = (
            Path(artifacts_root)
            if artifacts_root is not None
            else repo_root / "artifacts" / "local_demo_runs"
        )
        self.policy_path = (
            Path(policy_path)
            if policy_path is not None
            else repo_root / "policies" / "synthetic-release-v1.yaml"
        )

    def get_health(self) -> HealthResponse:
        """Return public health and system identity."""
        return HealthResponse(
            status="ok",
            project="ATABA | عَتَبة",
            tagline_ar="حين تجتاز البيانات شروط الإصدار.",
            tagline_en="When data passes release criteria.",
            version="0.2.1",
            mode="public_demo_readonly",
            read_only=True,
            cloud_calls_allowed=False,
            sdv_execution_allowed=False,
        )

    def _validate_run_id(self, run_id: str) -> None:
        """Validate run identifier against pattern and strict allowlist."""
        if not isinstance(run_id, str) or not SAFE_RUN_ID_REGEX.fullmatch(run_id):
            raise RunNotFoundError(f"Run ID '{run_id}' has an invalid format.")
        if run_id not in ALLOWLIST_SET:
            raise RunNotFoundError(f"Run ID '{run_id}' is not in the verified public catalog.")

    def _validate_table_name(self, table_name: str) -> None:
        """Validate table name against strict relational allowlist."""
        if not isinstance(table_name, str) or table_name not in ALLOWED_TABLES:
            raise TableNotFoundError(
                f"Table '{table_name}' is not recognized. Allowed tables: {sorted(ALLOWED_TABLES)}"
            )

    def _read_report(self, run_dir: Path) -> dict[str, Any]:
        """Safely read and parse measurement_report.json."""
        report_file = run_dir / "measurement_report.json"
        if not report_file.is_file():
            raise ArtifactReadError("Evaluation report artifact is missing.")
        try:
            data = json.loads(report_file.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Report JSON is not an object.")
            return data
        except Exception as exc:
            raise ArtifactReadError("Failed to parse evaluation report.") from exc

    def _read_manifest(self, run_dir: Path) -> dict[str, Any]:
        """Safely read and parse generation_manifest.json."""
        manifest_file = run_dir / "generation_manifest.json"
        if not manifest_file.is_file():
            return {}
        try:
            data = json.loads(manifest_file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _compute_row_counts(self, run_dir: Path, manifest: dict[str, Any]) -> RowCounts:
        """Extract row counts from manifest or CSV files without loading full tables."""
        manifest_rows = manifest.get("rows", {})
        if (
            isinstance(manifest_rows, dict)
            and all(k in manifest_rows for k in ("customers", "orders", "order_items"))
        ):
            c = int(manifest_rows["customers"])
            o = int(manifest_rows["orders"])
            i = int(manifest_rows["order_items"])
            return RowCounts(customers=c, orders=o, order_items=i, total=c + o + i)

        # Fallback to line counting in CSV files
        counts = {}
        for tbl in ("customers", "orders", "order_items"):
            csv_path = run_dir / f"{tbl}.csv"
            if csv_path.is_file():
                with csv_path.open("r", encoding="utf-8") as f:
                    # Subtract header row
                    lines = sum(1 for _ in f) - 1
                    counts[tbl] = max(0, lines)
            else:
                counts[tbl] = 0
        total = sum(counts.values())
        return RowCounts(
            customers=counts["customers"],
            orders=counts["orders"],
            order_items=counts["order_items"],
            total=total,
        )

    def list_runs(self) -> RunsListResponse:
        """List all verified demo runs with safe summary metadata."""
        summaries: list[RunSummary] = []

        for run_id in VERIFIED_RUN_ALLOWLIST:
            run_dir = self.artifacts_root / run_id
            if not run_dir.is_dir():
                continue
            try:
                report = self._read_report(run_dir)
                manifest = self._read_manifest(run_dir)
                row_counts = self._compute_row_counts(run_dir, manifest)

                metrics = report.get("metrics", {})
                fidelity_val = (
                    metrics.get("fidelity_per_table", {}).get("value", {})
                    if isinstance(metrics.get("fidelity_per_table"), dict)
                    else {}
                )
                exact_match = (
                    metrics.get("exact_match_rate", {}).get("value")
                    if isinstance(metrics.get("exact_match_rate"), dict)
                    else None
                )

                gen_at = manifest.get("provenance", {}).get("generated_at") or report.get("timestamp")
                ref_params = manifest.get("provenance", {}).get("reference_parameters") or report.get("reference_parameters", {})

                cust_count = row_counts.customers
                is_featured = (run_id == FEATURED_RUN_ID)
                title = (
                    f"Sample {cust_count} Customers ({row_counts.total} Total Records) • {report.get('decision', 'UNKNOWN')}"
                    if not is_featured
                    else f"⭐ Primary Featured: {cust_count} Customers ({row_counts.total} Total Records)"
                )

                summaries.append(
                    RunSummary(
                        run_id=run_id,
                        decision=str(report.get("decision", "UNKNOWN")),
                        lineage_status=str(report.get("lineage_status", "UNVERIFIED")),
                        reasons=[str(r) for r in report.get("reasons", [])],
                        row_counts=row_counts,
                        reference_parameters=ref_params,
                        fidelity_per_table={
                            tbl: (float(fidelity_val[tbl]) if tbl in fidelity_val and fidelity_val[tbl] is not None else None)
                            for tbl in ("customers", "orders", "order_items")
                        },
                        exact_match_rate=float(exact_match) if exact_match is not None else None,
                        generated_at=str(gen_at) if gen_at else None,
                        is_featured=is_featured,
                        display_title=title,
                    )
                )
            except Exception:
                # Omit any corrupt individual directory safely
                continue

        return RunsListResponse(
            total=len(summaries),
            featured_run_id=FEATURED_RUN_ID,
            runs=summaries,
        )

    def get_run_detail(self, run_id: str) -> RunDetailResponse:
        """Return comprehensive verified evaluation evidence for a run."""
        self._validate_run_id(run_id)
        run_dir = self.artifacts_root / run_id
        if not run_dir.is_dir():
            raise RunNotFoundError(f"Run directory for '{run_id}' not found on disk.")

        report = self._read_report(run_dir)
        manifest = self._read_manifest(run_dir)
        row_counts = self._compute_row_counts(run_dir, manifest)

        # Parse checks safely
        checks_raw = report.get("checks", [])
        checks: list[CheckDetail] = []
        if isinstance(checks_raw, list):
            for c in checks_raw:
                if isinstance(c, dict) and "name" in c:
                    checks.append(
                        CheckDetail(
                            name=str(c.get("name")),
                            status=str(c.get("status", "UNKNOWN")),
                            kind=str(c.get("kind", "unknown")),
                            value=c.get("value"),
                            detail=str(c.get("detail", "")),
                        )
                    )

        # Parse table schemas from generation metadata
        schemas: list[TableSchemaInfo] = []
        tables_meta = (
            manifest.get("generation_metadata", {})
            .get("metadata", {})
            .get("tables", {})
        )
        if isinstance(tables_meta, dict):
            for tbl_name, t_meta in tables_meta.items():
                if isinstance(t_meta, dict):
                    cols_info = t_meta.get("columns", {})
                    pk = str(t_meta.get("primary_key", ""))
                    cols = list(cols_info.keys())
                    types = {col: str(cols_info[col].get("sdtype", "unknown")) for col in cols}
                    schemas.append(
                        TableSchemaInfo(
                            table_name=tbl_name,
                            primary_key=pk,
                            columns=cols,
                            column_types=types,
                        )
                    )

        runtime = report.get("runtime_versions", {})
        runtime_versions = {
            "sdv": str(runtime.get("sdv", "1.17.0")),
            "rdt": str(runtime.get("rdt", "1.14.0")),
        }

        return RunDetailResponse(
            run_id=run_id,
            evaluation_run_id=str(report.get("evaluation_run_id") or report.get("run_id", "")),
            decision=str(report.get("decision", "UNKNOWN")),
            reasons=[str(r) for r in report.get("reasons", [])],
            lineage_status=str(report.get("lineage_status", "UNVERIFIED")),
            reference_parameters=report.get("reference_parameters", {}),
            reference_hash=str(report.get("reference_hash", "")),
            candidate_content_hash=str(report.get("candidate_content_hash", "")),
            policy_version=str(report.get("policy_version", "1.0.0")),
            policy_hash=str(report.get("policy_hash", "")),
            generator_version=str(report.get("generator_version", "sdv-hma/1.17.0")),
            runtime_versions=runtime_versions,
            checks=checks,
            metrics=report.get("metrics", {}),
            row_counts=row_counts,
            schemas=schemas,
            privacy_disclaimer="NO_PRIVACY_CERTIFICATION. Behavioral exact-match check only; DCR is disabled.",
            data_limitation_note=(
                "Real local SDV demo artifact. The overall policy decision is REVIEW_REQUIRED "
                "because order_items statistical fidelity was below the 0.80 threshold. "
                "Hard structural integrity checks (foreign keys, uniqueness) passed."
            ),
        )

    def get_table_data(
        self, run_id: str, table_name: str, limit: int = 50, offset: int = 0
    ) -> TableDataResponse:
        """Return safe, paginated tabular preview for one of the three tables."""
        self._validate_run_id(run_id)
        self._validate_table_name(table_name)

        run_dir = self.artifacts_root / run_id
        csv_path = run_dir / f"{table_name}.csv"
        if not csv_path.is_file():
            raise TableNotFoundError(f"Table data file '{table_name}.csv' does not exist.")

        # Enforce bounds on pagination
        safe_limit = max(1, min(100, int(limit)))
        safe_offset = max(0, int(offset))

        try:
            df = pd.read_csv(csv_path)
        except Exception as exc:
            raise ArtifactReadError("Could not parse table CSV.") from exc

        total_rows = len(df)
        sliced = df.iloc[safe_offset : safe_offset + safe_limit]

        # Convert NaN and Inf to None for valid JSON serialization
        records: list[dict[str, Any]] = (
            sliced.where(pd.notnull(sliced), None).to_dict(orient="records")
        )

        # Map Pandas types to human-readable JSON/data types
        type_mapping: dict[str, str] = {}
        for col, dtype in df.dtypes.items():
            dt_str = str(dtype).lower()
            if "int" in dt_str:
                type_mapping[col] = "integer"
            elif "float" in dt_str:
                type_mapping[col] = "float"
            elif "bool" in dt_str:
                type_mapping[col] = "boolean"
            else:
                type_mapping[col] = "string"

        return TableDataResponse(
            run_id=run_id,
            table_name=table_name,
            total_rows=total_rows,
            limit=safe_limit,
            offset=safe_offset,
            columns=list(df.columns),
            column_types=type_mapping,
            rows=records,
        )

    def get_policy(self) -> PolicyResponse:
        """Load and return the verified active release policy."""
        if not self.policy_path.is_file():
            raise ArtifactReadError("Release policy YAML file does not exist.")

        try:
            policy_data, policy_hash = load_policy(self.policy_path)
            return PolicyResponse(
                policy_id=str(policy_data.get("policy_id", "synthetic-release")),
                policy_version=str(policy_data.get("policy_version", "1.0.0")),
                policy_hash=policy_hash,
                quality=policy_data.get("quality", {}),
                privacy=policy_data.get("privacy", {}),
                integrity=policy_data.get("integrity", {}),
                release=policy_data.get("release", {}),
            )
        except Exception as exc:
            raise ArtifactReadError("Policy file is invalid or could not be loaded.") from exc
