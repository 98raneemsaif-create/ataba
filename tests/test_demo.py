import json

import pandas as pd
import pytest

from gate.demo import DemoRunError, run_local_demo
from gate.generate import GenerationResult
from gate.models import Decision


def _tables():
    return {
        "customers": pd.DataFrame({"customer_id": ["C1"], "region": ["Riyadh"], "age_group": ["25-34"]}),
        "orders": pd.DataFrame({"order_id": ["O1"], "customer_id": ["C1"], "order_date": ["2025-01-01"], "status": ["completed"]}),
        "order_items": pd.DataFrame({"item_id": ["I1"], "order_id": ["O1"], "category": ["Home"], "quantity": [1], "price": [10.0]}),
    }


def _report(decision="REVIEW_REQUIRED"):
    return {
        "decision": decision,
        "lineage_status": "VERIFIED",
        "generation_run_id": "generation-run",
        "evaluation_run_id": "evaluation-run",
        "reference_hash": "a" * 64,
        "candidate_content_hash": "b" * 64,
        "candidate_hash_binding_run_id": "generation-run",
        "reasons": ["measured fidelity below threshold"],
        "checks": [],
        "metrics": {},
    }


def test_demo_runs_generation_and_evaluation_in_unique_directory(monkeypatch, tmp_path):
    tables = _tables()
    calls = {}

    def fake_generate(reference, *, backend, seed, scale):
        calls["generate"] = (backend, seed, scale)
        return GenerationResult(tables, "sdv-hma", {"sdv_version": "test"})

    def fake_evaluate(reference, candidate_dir, policy_path, report_path, **kwargs):
        calls["evaluate"] = (candidate_dir, kwargs)
        report_path.write_text(json.dumps(_report()), encoding="utf-8")
        return type("EvaluationResult", (), {"decision": Decision.REVIEW_REQUIRED})()

    monkeypatch.setattr("gate.demo.generate", fake_generate)
    monkeypatch.setattr("gate.demo.evaluate_candidate", fake_evaluate)
    policy = tmp_path / "policy.yaml"
    policy.write_text("policy", encoding="utf-8")

    result = run_local_demo(customers=12, seed=2026, scale=0.5, output_root=tmp_path, policy_path=policy)

    assert result.decision == "REVIEW_REQUIRED"
    assert result.output_dir.parent == tmp_path
    assert result.output_dir.is_dir()
    assert calls["generate"] == ("sdv", 2026, 0.5)
    assert calls["evaluate"][1]["reference_customers"] == 12
    assert set(result.tables) == {"customers", "orders", "order_items"}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"customers": 11, "seed": 1, "scale": 0.5},
        {"customers": 12, "seed": -1, "scale": 0.5},
        {"customers": 12, "seed": 1, "scale": 0.0},
        {"customers": 12, "seed": 1, "scale": 2.1},
    ],
)
def test_demo_rejects_unsafe_parameters_without_creating_output(tmp_path, kwargs):
    with pytest.raises(ValueError):
        run_local_demo(**kwargs, output_root=tmp_path, policy_path=tmp_path / "policy.yaml")
    assert not list(tmp_path.iterdir())


def test_demo_fails_when_generation_output_is_incomplete(monkeypatch, tmp_path):
    policy = tmp_path / "policy.yaml"
    policy.write_text("policy", encoding="utf-8")
    monkeypatch.setattr(
        "gate.demo.generate",
        lambda *args, **kwargs: GenerationResult(_tables(), "sdv-hma", {}),
    )
    def incomplete_export(result, output_dir, **kwargs):
        output_dir.mkdir()
        result.tables["customers"].to_csv(output_dir / "customers.csv", index=False)

    monkeypatch.setattr("gate.demo.export", incomplete_export)

    with pytest.raises(DemoRunError, match="missing orders.csv"):
        run_local_demo(customers=12, seed=1, scale=0.5, output_root=tmp_path, policy_path=policy)


def test_demo_rejects_report_that_disagrees_with_policy_result(monkeypatch, tmp_path):
    tables = _tables()
    policy = tmp_path / "policy.yaml"
    policy.write_text("policy", encoding="utf-8")
    monkeypatch.setattr(
        "gate.demo.generate",
        lambda *args, **kwargs: GenerationResult(tables, "sdv-hma", {}),
    )

    def fake_evaluate(reference, candidate_dir, policy_path, report_path, **kwargs):
        report_path.write_text(json.dumps(_report("APPROVED")), encoding="utf-8")
        return type("EvaluationResult", (), {"decision": Decision.REVIEW_REQUIRED})()

    monkeypatch.setattr("gate.demo.evaluate_candidate", fake_evaluate)
    with pytest.raises(DemoRunError, match="does not match policy result"):
        run_local_demo(customers=12, seed=1, scale=0.5, output_root=tmp_path, policy_path=policy)


def test_streamlit_check_values_are_arrow_serializable():
    pytest.importorskip("streamlit")
    import pyarrow as pa
    from app.streamlit_app import _check_rows

    rows = _check_rows({"checks": [
        {"name": "hard", "kind": "hard", "status": "PASS", "value": 0, "detail": ""},
        {"name": "fidelity", "kind": "risk", "status": "PASS", "value": {"customers": 0.9}, "detail": ""},
    ]})
    table = pa.Table.from_pandas(pd.DataFrame(rows), preserve_index=False)
    assert table.num_rows == 2
    assert all(isinstance(row["measured value"], str) for row in rows)


def test_review_explanation_uses_actual_fidelity_and_policy_threshold():
    from app.streamlit_app import _decision_explanation, _fidelity_rows

    report = {
        "decision": "REVIEW_REQUIRED",
        "reasons": ["Fidelity below per-table threshold or check flagged failure"],
        "checks": [],
        "metrics": {
            "fidelity_per_table": {
                "value": {"customers": 0.91, "orders": 0.83, "order_items": 0.3835}
            },
            "exact_match_rate": {"value": 0.0},
        },
    }
    policy = {
        "quality": {"min_fidelity_per_table": 0.80},
        "privacy": {"max_exact_match_rate": 0.01, "critical_exact_match_rate": 0.20},
        "integrity": {
            "max_foreign_key_violations": 0,
            "max_duplicate_primary_keys": 0,
            "max_constraint_violations": 0,
        },
    }

    explanation = _decision_explanation(report, policy)
    assert explanation == [
        "Order items scored 0.38 in statistical similarity, below the required minimum of 0.80."
    ]
    rows = _fidelity_rows(report, policy)
    assert rows[-1]["policy result"] == "Needs review"
    assert rows[-1]["score"] == 0.3835


def test_error_explanation_is_fail_closed_and_uses_recorded_reason():
    from app.streamlit_app import _decision_explanation

    report = {"decision": "ERROR", "reasons": ["Check error: fidelity_per_table: missing"]}
    policy = {
        "quality": {"min_fidelity_per_table": 0.80},
        "privacy": {"max_exact_match_rate": 0.01, "critical_exact_match_rate": 0.20},
        "integrity": {
            "max_foreign_key_violations": 0,
            "max_duplicate_primary_keys": 0,
            "max_constraint_violations": 0,
        },
    }

    assert _decision_explanation(report, policy) == ["Check error: fidelity_per_table: missing"]


def test_numeric_controls_use_number_inputs_and_have_stable_bindings():
    source = open("app/streamlit_app.py", encoding="utf-8").read()
    assert "st.slider" not in source
    assert "SLIDER_DIRECTION_CSS" not in source
    assert "st.number_input" in source
    assert 'min_value=12, max_value=500, value=30, step=1' in source
    assert 'min_value=0.1, max_value=2.0, value=0.5, step=0.1' in source
    assert 'format="%d"' in source
    assert 'format="%.2f"' in source
    assert 'key="reference_customers"' in source
    assert 'key="sample_scale"' in source
    assert 'customers=int(customers)' in source
    assert 'scale=float(scale)' in source


def test_bilingual_translation_preserves_actual_review_evidence():
    from app.streamlit_app import TRANSLATIONS, _decision_explanation, _layout_css

    report = {
        "decision": "REVIEW_REQUIRED",
        "checks": [],
        "metrics": {
            "fidelity_per_table": {
                "value": {"customers": 0.91, "orders": 0.83, "order_items": 0.3835}
            },
            "exact_match_rate": {"value": 0.0},
        },
    }
    policy = {
        "quality": {"min_fidelity_per_table": 0.80},
        "privacy": {"max_exact_match_rate": 0.01, "critical_exact_match_rate": 0.20},
        "integrity": {
            "max_foreign_key_violations": 0,
            "max_duplicate_primary_keys": 0,
            "max_constraint_violations": 0,
        },
    }

    english = _decision_explanation(report, policy, "en")
    arabic = _decision_explanation(report, policy, "ar")
    assert english == ["Order items scored 0.38 in statistical similarity, below the required minimum of 0.80."]
    assert len(arabic) == 1
    assert "0.38" in arabic[0] and "0.80" in arabic[0]
    assert arabic[0] != english[0]
    assert set(TRANSLATIONS["en"]) == set(TRANSLATIONS["ar"])
    assert "direction: rtl" in _layout_css("ar")
    assert "direction: ltr" in _layout_css("en")


def test_fidelity_display_separates_measurement_status_from_policy_result():
    from app.streamlit_app import _fidelity_rows

    report = {
        "metrics": {
            "fidelity_per_table": {
                "status": "PASS",
                "value": {"customers": 0.91, "orders": 0.75, "order_items": 0.38},
            }
        }
    }
    policy = {"quality": {"min_fidelity_per_table": 0.80}}

    rows = _fidelity_rows(report, policy, "ar")
    assert rows[0]["حالة القياس"] == "تم احتساب القياس"
    assert rows[0]["نتيجة شرط الإصدار"] == "اجتاز الحد المطلوب"
    assert rows[1]["نتيجة شرط الإصدار"] == "أقل من الحد المطلوب"
    assert rows[1]["الجدول"].endswith("(orders)")


def test_arabic_copy_explains_real_generation_controls_and_decision_semantics():
    from app.streamlit_app import ARABIC_COPY, _decision_explanation, _t

    assert "البيانات المرجعية" in ARABIC_COPY["customers_help"]
    assert "إصدارات الحزم" in ARABIC_COPY["seed_help"]
    assert _t("ar", "expected_rows", customers=30, scale=0.5, expected=15).startswith("مع 30")
    report = {
        "decision": "REVIEW_REQUIRED",
        "metrics": {"fidelity_per_table": {"value": {"customers": 0.91, "orders": 0.75, "order_items": 0.38}}, "exact_match_rate": {"value": 0.0}},
        "checks": [],
        "reasons": [],
    }
    policy = {"quality": {"min_fidelity_per_table": 0.80}, "privacy": {"max_exact_match_rate": 0.01, "critical_exact_match_rate": 0.20}, "integrity": {"max_foreign_key_violations": 0, "max_duplicate_primary_keys": 0, "max_constraint_violations": 0}}
    explanation = _decision_explanation(report, policy, "ar")
    assert any("الطلبات" in item and "0.75" in item and "0.80" in item for item in explanation)


def test_language_switching_keeps_results_separate_from_language_state():
    from app.streamlit_app import main

    source = open("app/streamlit_app.py", encoding="utf-8").read()
    assert 'st.session_state["language"]' in source
    assert 'st.session_state["demo_run"]' in source
    assert "run_local_demo" in source
    main_source = source[source.index("def main") :]
    assert main_source.index('st.session_state["language"]') < main_source.index("run_local_demo")
    assert main.__name__ == "main"

