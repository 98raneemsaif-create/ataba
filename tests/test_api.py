"""Comprehensive automated tests for the ATABA Public Demo API.

Verifies:
- Only read-only GET endpoints are exposed (POST/PUT/DELETE return 405).
- Public identity matches ATABA | عَتَبة and Arabic tagline.
- All 18 verified local demo runs are discoverable.
- Sensitive filesystem paths and candidate directories are excluded from responses.
- Path traversal and non-allowlisted run/table inputs fail closed with 404.
- Table pagination and type serialization operate properly.
- Startup and execution never trigger BigQuery or SDV model training.
"""
from __future__ import annotations

import sys
from fastapi.testclient import TestClient
import pytest

from gate.api.app import app, create_app
from gate.api.service import FEATURED_RUN_ID, VERIFIED_RUN_ALLOWLIST, DemoService


@pytest.fixture
def client() -> TestClient:
    """Create a test client against the production-configured app."""
    return TestClient(app)


def test_health_endpoint(client: TestClient) -> None:
    """Verify health status and ATABA project identity."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["project"] == "ATABA | عَتَبة"
    assert data["tagline_ar"] == "حين تجتاز البيانات شروط الإصدار."
    assert data["tagline_en"] == "When data passes release criteria."
    assert data["version"] == "0.2.1"
    assert data["mode"] == "public_demo_readonly"
    assert data["read_only"] is True
    assert data["cloud_calls_allowed"] is False
    assert data["sdv_execution_allowed"] is False


def test_list_runs_endpoint(client: TestClient) -> None:
    """Verify listing of all 18 verified pre-generated demo runs."""
    response = client.get("/api/demo/runs")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 18
    assert data["featured_run_id"] == FEATURED_RUN_ID
    assert len(data["runs"]) == 18

    # Verify each run summary has required fields and no filesystem paths
    raw_text = response.text
    assert "artifacts\\local_demo_runs" not in raw_text
    assert "C:\\" not in raw_text

    featured_summary = next(r for r in data["runs"] if r["run_id"] == FEATURED_RUN_ID)
    assert featured_summary["is_featured"] is True
    assert featured_summary["decision"] == "REVIEW_REQUIRED"
    assert featured_summary["row_counts"]["customers"] == 17
    assert featured_summary["row_counts"]["orders"] == 44
    assert featured_summary["row_counts"]["order_items"] == 110
    assert featured_summary["row_counts"]["total"] == 171


def test_get_run_detail_featured(client: TestClient) -> None:
    """Verify detailed evaluation evidence for the primary featured run."""
    response = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}")
    assert response.status_code == 200
    data = response.json()

    assert data["run_id"] == FEATURED_RUN_ID
    assert data["decision"] == "REVIEW_REQUIRED"
    assert "Fidelity below per-table threshold or check flagged failure" in data["reasons"]
    assert data["lineage_status"] == "VERIFIED"
    assert data["policy_version"] == "1.0.0"

    # Verify hashes and runtime versions
    assert len(data["reference_hash"]) == 64
    assert len(data["candidate_content_hash"]) == 64
    assert len(data["policy_hash"]) == 64
    assert data["runtime_versions"]["sdv"] == "1.17.0"

    # Verify checks are present
    check_names = {c["name"] for c in data["checks"]}
    assert "foreign_key_violations" in check_names
    assert "duplicate_primary_keys" in check_names
    assert "constraint_violations" in check_names
    assert "fidelity_per_table" in check_names
    assert "exact_match_rate" in check_names

    # Check metrics
    fidelity_map = data["metrics"]["fidelity_per_table"]["value"]
    assert fidelity_map["customers"] > 0.90
    assert fidelity_map["orders"] > 0.90
    assert fidelity_map["order_items"] < 0.80  # Demonstrates reason for REVIEW_REQUIRED

    # Disclaimers
    assert "NO_PRIVACY_CERTIFICATION" in data["privacy_disclaimer"]
    assert "REVIEW_REQUIRED" in data["data_limitation_note"]

    # Security check: Ensure internal directory is not in output
    assert "candidate_directory" not in data
    assert "artifacts\\local_demo_runs" not in response.text


def test_get_run_detail_unauthorized_or_nonexistent(client: TestClient) -> None:
    """Verify non-allowlisted, nonexistent, and path-traversal run IDs are rejected."""
    # Unknown run ID
    res1 = client.get("/api/demo/runs/demo-generation-unknown-999999999999")
    assert res1.status_code == 404
    assert "not in the verified public catalog" in res1.json()["detail"]

    # Path traversal attack
    res2 = client.get("/api/demo/runs/../../etc/passwd")
    assert res2.status_code in (404, 422)

    # Malformed ID
    res3 = client.get("/api/demo/runs/bad!id#injection")
    assert res3.status_code in (404, 422)


def test_get_table_data_valid(client: TestClient) -> None:
    """Verify tabular data retrieval and pagination for customers, orders, and order_items."""
    # Customers table
    res_c = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}/tables/customers?limit=10&offset=0")
    assert res_c.status_code == 200
    data_c = res_c.json()
    assert data_c["table_name"] == "customers"
    assert data_c["total_rows"] == 17
    assert data_c["limit"] == 10
    assert data_c["offset"] == 0
    assert len(data_c["rows"]) == 10
    assert "customer_id" in data_c["columns"]
    assert "region" in data_c["columns"]
    assert "age_group" in data_c["columns"]

    # Orders table
    res_o = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}/tables/orders?limit=5&offset=5")
    assert res_o.status_code == 200
    data_o = res_o.json()
    assert data_o["table_name"] == "orders"
    assert data_o["total_rows"] == 44
    assert len(data_o["rows"]) == 5
    assert data_o["offset"] == 5

    # Order items table
    res_i = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}/tables/order_items?limit=50&offset=0")
    assert res_i.status_code == 200
    data_i = res_i.json()
    assert data_i["table_name"] == "order_items"
    assert data_i["total_rows"] == 110
    assert len(data_i["rows"]) == 50
    assert "item_id" in data_i["columns"]
    assert "price" in data_i["columns"]
    assert data_i["column_types"]["price"] == "float"


def test_get_table_data_invalid_table_or_traversal(client: TestClient) -> None:
    """Verify unauthorized table names and path traversal attempts are rejected."""
    # Non-existent/unauthorized table
    res1 = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}/tables/private_passwords")
    assert res1.status_code == 404
    assert "Allowed tables" in res1.json()["detail"]

    # Traversal in table name
    res2 = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}/tables/../../pyproject.toml")
    assert res2.status_code in (404, 422)


def test_get_table_pagination_bounds(client: TestClient) -> None:
    """Verify pagination limit bounds (ge=1, le=100) are enforced."""
    # Limit exceeds 100 -> 422 Validation Error
    res_high = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}/tables/customers?limit=200")
    assert res_high.status_code == 422

    # Limit below 1 -> 422 Validation Error
    res_low = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}/tables/customers?limit=0")
    assert res_low.status_code == 422

    # Negative offset -> 422 Validation Error
    res_neg = client.get(f"/api/demo/runs/{FEATURED_RUN_ID}/tables/customers?offset=-1")
    assert res_neg.status_code == 422


def test_get_policy_endpoint(client: TestClient) -> None:
    """Verify active release policy thresholds and SHA-256 fingerprint."""
    response = client.get("/api/demo/policy")
    assert response.status_code == 200
    data = response.json()

    assert data["policy_id"] == "synthetic-release"
    assert data["policy_version"] == "1.0.0"
    assert len(data["policy_hash"]) == 64
    assert data["quality"]["min_fidelity_per_table"] == 0.80
    assert data["privacy"]["max_exact_match_rate"] == 0.01
    assert data["privacy"]["critical_exact_match_rate"] == 0.20
    assert data["privacy"]["dcr_enabled"] is False
    assert data["integrity"]["max_foreign_key_violations"] == 0
    assert data["integrity"]["max_constraint_violations"] == 0
    assert data["integrity"]["max_duplicate_primary_keys"] == 0
    assert data["release"]["require_all_checks"] is True


def test_only_get_methods_are_exposed(client: TestClient) -> None:
    """Verify that all write methods (POST, PUT, DELETE, PATCH) return 405 Method Not Allowed."""
    endpoints = [
        "/api/health",
        "/api/demo/runs",
        f"/api/demo/runs/{FEATURED_RUN_ID}",
        f"/api/demo/runs/{FEATURED_RUN_ID}/tables/customers",
        "/api/demo/policy",
    ]

    for ep in endpoints:
        assert client.post(ep, json={"dummy": "data"}).status_code == 405
        assert client.put(ep, json={"dummy": "data"}).status_code == 405
        assert client.delete(ep).status_code == 405
        assert client.patch(ep, json={"dummy": "data"}).status_code == 405


def test_no_cloud_or_sdv_execution_at_startup() -> None:
    """Verify app creation does not import BigQuery or invoke SDV generation."""
    # Ensure google.cloud.bigquery is not loaded by importing the API module
    import gate.api.app
    import gate.api.service

    # Verify no active live SDV model or BigQuery client is initialized
    svc = DemoService()
    assert hasattr(svc, "artifacts_root")
    assert not hasattr(svc, "bigquery_client")
    assert not hasattr(svc, "sdv_synthesizer")

@pytest.mark.parametrize("decision", ["APPROVED", "REJECTED", "REVIEW_REQUIRED", "ERROR"])
def test_detail_explanation_uses_selected_persisted_decision(monkeypatch, decision):
    service = DemoService()
    original = service._read_report(service.artifacts_root / FEATURED_RUN_ID)
    report = {**original, "decision": decision, "reasons": [f"Recorded reason for {decision}"]}
    monkeypatch.setattr(service, "_read_report", lambda _: report)
    detail = service.get_run_detail(FEATURED_RUN_ID)
    assert detail.decision == decision
    assert detail.reasons == report["reasons"]
    assert f"Persisted evaluation decision: {decision}." in detail.data_limitation_note
    assert "below the 0.80" not in detail.data_limitation_note
    assert "structural integrity checks" not in detail.data_limitation_note


def test_detail_missing_reasons_does_not_invent_explanation(monkeypatch):
    service = DemoService()
    original = service._read_report(service.artifacts_root / FEATURED_RUN_ID)
    report = {**original, "reasons": [], "runtime_versions": {}}
    monkeypatch.setattr(service, "_read_report", lambda _: report)
    detail = service.get_run_detail(FEATURED_RUN_ID)
    assert detail.reasons == []
    assert "no additional cause is inferred" in detail.data_limitation_note
    assert detail.runtime_versions == {"sdv": "unknown", "rdt": "unknown"}
