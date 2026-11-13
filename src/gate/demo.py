"""Local presentation-layer orchestration for the Streamlit demo.

This module deliberately reuses the production generation and measurement
entry points. It has no cloud, BigQuery, or publication imports.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from uuid import uuid4

import pandas as pd

from gate.generate import GenerationError, export, generate
from gate.canonical import canonical_reference_hash
from gate.measure_cli import evaluate_candidate
from gate.reference import make_reference


TABLES = ("customers", "orders", "order_items")
DEFAULT_POLICY = Path("policies/synthetic-release-v1.yaml")
DEFAULT_OUTPUT_ROOT = Path("artifacts/local_demo_runs")
_SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{7,63}$")


class DemoRunError(RuntimeError):
    """A local demo run could not produce complete generation/evaluation output."""


@dataclass(frozen=True)
class DemoRun:
    output_dir: Path
    generation_run_id: str
    evaluation_run_id: str
    tables: dict[str, pd.DataFrame]
    report: dict

    @property
    def decision(self) -> str:
        return str(self.report.get("decision", "ERROR"))


def _validate_parameters(customers: int, seed: int, scale: float) -> None:
    if type(customers) is not int or not 12 <= customers <= 500:
        raise ValueError("customers must be an integer between 12 and 500")
    if type(seed) is not int or not 0 <= seed <= 2**31 - 1:
        raise ValueError("seed must be an integer between 0 and 2^31-1")
    if type(scale) not in (int, float) or not 0.1 <= float(scale) <= 2.0:
        raise ValueError("scale must be between 0.1 and 2.0")


def _read_tables(output_dir: Path) -> dict[str, pd.DataFrame]:
    tables: dict[str, pd.DataFrame] = {}
    for table in TABLES:
        path = output_dir / f"{table}.csv"
        if not path.is_file():
            raise DemoRunError(f"Generated output is incomplete: missing {path.name}")
        frame = pd.read_csv(path)
        if frame.empty:
            raise DemoRunError(f"Generated output is incomplete: {path.name} is empty")
        tables[table] = frame
    return tables


def _new_run_id(prefix: str) -> str:
    run_id = f"{prefix}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{uuid4().hex[:12]}"
    if not _SAFE_RUN_ID.fullmatch(run_id):
        raise DemoRunError("Could not create a safe isolated run identifier")
    return run_id


def run_local_demo(
    *,
    customers: int,
    seed: int,
    scale: float,
    output_root: str | Path = DEFAULT_OUTPUT_ROOT,
    policy_path: str | Path = DEFAULT_POLICY,
) -> DemoRun:
    """Run one isolated local SDV generation and measured policy evaluation.

    The output directory is unique per invocation and is intentionally under
    the repository's ignored ``artifacts`` tree. Existing artifacts are never
    reused or overwritten.
    """
    _validate_parameters(customers, seed, scale)
    policy = Path(policy_path)
    if not policy.is_file():
        raise DemoRunError(f"Policy file does not exist: {policy}")

    generation_run_id = _new_run_id("demo-generation")
    evaluation_run_id = _new_run_id("demo-evaluation")
    output_dir = Path(output_root) / generation_run_id
    if output_dir.exists():
        raise DemoRunError(f"Refusing to reuse existing demo directory: {output_dir}")

    try:
        reference = make_reference(customers, seed)
        generated = generate(reference, backend="sdv", seed=seed, scale=float(scale))
        export(
            generated,
            output_dir,
            provenance={
                "generation_run_id": generation_run_id,
                "reference_parameters": {"customers": customers, "seed": seed},
                "reference_hash": canonical_reference_hash(
                    reference, customers=customers, seed=seed
                ),
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        tables = _read_tables(output_dir)
        report_path = output_dir / "measurement_report.json"
        evaluation = evaluate_candidate(
            reference,
            output_dir,
            policy,
            report_path,
            run_id=evaluation_run_id,
            reference_customers=customers,
            reference_seed=seed,
        )
        if not report_path.is_file():
            raise DemoRunError("Evaluation did not produce measurement_report.json")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if not isinstance(report, dict) or report.get("decision") not in {
            "APPROVED", "REVIEW_REQUIRED", "REJECTED", "ERROR"
        }:
            raise DemoRunError("Evaluation report has no valid policy decision")
        if report["decision"] != evaluation.decision.value:
            raise DemoRunError("Evaluation report decision does not match policy result")
        return DemoRun(
            output_dir=output_dir,
            generation_run_id=generation_run_id,
            evaluation_run_id=evaluation_run_id,
            tables=tables,
            report=report,
        )
    except (GenerationError, ValueError, OSError, json.JSONDecodeError) as exc:
        raise DemoRunError(f"Local generation/evaluation failed: {exc}") from exc
    except Exception as exc:
        raise DemoRunError(f"Unexpected local generation/evaluation failure: {type(exc).__name__}: {exc}") from exc

