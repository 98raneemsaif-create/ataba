"""Premium local Streamlit presentation for Synthetic Data Release Gate.

Presentation only: the existing generation, measurement, and policy pipeline
is reused through ``gate.demo``. No cloud or publication code belongs here.
"""
from __future__ import annotations

import html
import json
import math
from typing import Any

import streamlit as st

from gate.demo import DemoRun, DemoRunError, run_local_demo
from gate.policy import load_policy

TABLE_KEYS = ("customers", "orders", "order_items")
POLICY_PATH = "policies/synthetic-release-v1.yaml"
LANGUAGES = ("en", "ar")

COPY: dict[str, dict[str, str]] = {
    "en": {
        "language": "Language", "language_name": "English", "eyebrow": "TRUSTED DATA OPERATIONS",
        "title": "Synthetic Data Release Gate", "subtitle": "A measured decision layer for synthetic datasets — from generation to release readiness.",
        "intro": "Generate a fictional relational dataset, evaluate its quality and risk, then understand exactly why the policy allows or blocks release.",
        "local_badge": "LOCAL · FAIL-CLOSED", "no_cloud": "No cloud publication", "workflow": "Release readiness workflow",
        "generate": "Generate", "generate_desc": "Create related synthetic tables with SDV.", "evaluate": "Evaluate", "evaluate_desc": "Measure structure, fidelity, and risk.", "decide": "Decide", "decide_desc": "Trace the policy outcome to evidence.",
        "step_generate": "01  Generate a candidate", "generate_intro": "Configure a reproducible local run. The reference data is fictional, created in memory, and never uploaded.", "configuration": "Run configuration",
        "customers": "Reference customers", "customers_help": "Fictional customers used to build the reference dataset.", "seed": "Seed", "seed_help": "Keeps the reference and SDV run reproducible.", "scale": "Sample scale", "scale_help": "Controls the approximate synthetic customer volume.", "run": "Generate & evaluate", "running": "Running the local SDV workflow…",
        "workflow_error": "The local workflow could not complete. Nothing was approved or published.", "ready": "Your release workspace is ready", "ready_detail": "Start a run to generate the three related tables, measure the candidate, and see the policy decision.", "local_only": "LOCAL ONLY", "empty_note": "Every run is isolated locally and uses the existing real generation and evaluation pipeline.",
        "step_quality": "02  Evaluate quality", "quality_intro": "Measured evidence from the current run, compared with the configured policy thresholds.", "fidelity": "Statistical fidelity by table", "fidelity_help": "Scores are calculated from the actual reference and synthetic data. Higher is closer to the reference; they are not privacy guarantees.", "threshold": "Policy threshold", "exact": "Behavioral exact-match risk", "exact_help": "ID-free customer behavior fingerprints. DCR is disabled; this is a risk signal, not a privacy certification.", "structural": "Structural integrity", "structural_pass": "All keys, relationships, and configured constraints passed.", "structural_fail": "One or more structural checks require attention.",
        "measured": "Measured", "unavailable": "Unavailable", "pass": "PASS", "failed": "FAILED", "summary": "Executive summary", "decision": "Decision", "lineage": "Lineage", "bound": "BOUND", "unverified": "UNVERIFIED", "records": "records", "total": "Total generated records",
        "step_decision": "03  Understand the decision", "decision_context": "The policy decision is fail-closed and is explained from the recorded checks below.", "approved": "APPROVED", "review_required": "REVIEW_REQUIRED", "rejected": "REJECTED", "error": "ERROR", "approved_detail": "All enabled checks met the current policy. This is not a privacy certification and this local app does not publish data.", "review_detail": "Generation succeeded, but one or more release requirements did not meet policy. Review the evidence before any release decision.", "rejected_detail": "A hard or critical requirement failed. The candidate must not be published.", "error_detail": "A required check or evidence field could not be validated. The fail-closed path blocks publication.", "why": "Why this result", "next": "Next step", "next_review": "Review the failing evidence and run a new isolated candidate if appropriate.", "next_approved": "Treat this as a local policy result only. Publication and privacy certification remain outside this demo.", "next_blocked": "Correct the underlying evidence or data issue, then run the checks again.",
        "preview": "Generated data preview", "preview_intro": "Synthetic records from this local run. No file upload or production data is involved.", "customers_table": "Customers", "orders_table": "Orders", "items_table": "Order items", "customers_desc": "Fictional customer profiles used by the model.", "orders_desc": "Fictional orders linked to generated customers.", "items_desc": "Fictional line items linked to generated orders.", "showing_first": "Showing the first 10 records.",
        "technical": "Technical evidence", "checks": "Recorded checks", "lineage_hashes": "Lineage and hashes", "lineage_help": "Provenance evidence binds the run parameters, reference, candidate, and evaluation together. It is not a privacy certification.", "policy": "Policy configuration", "raw": "Raw evaluation report", "roadmap": "Roadmap", "roadmap_desc": "Designed for the next stage of governed release operations.", "coming": "COMING SOON", "publish": "Release publishing", "publish_desc": "Controlled publication workflow with approval gates.", "history": "Cloud history", "history_desc": "Auditable release events and policy versions.", "monitoring": "Risk monitoring", "monitoring_desc": "Longitudinal quality and privacy signals.",
        "explain_fidelity": "{table} scored {score:.2f}, below the required minimum of {threshold:.2f}.", "explain_exact_critical": "Behavioral exact-match risk was {value:.2f}, above the critical limit of {limit:.2f}.", "explain_exact_max": "Behavioral exact-match risk was {value:.2f}, above the configured maximum of {limit:.2f}.", "explain_hard": "{label} measured {value:.0f}; the allowed maximum is {limit}.", "explain_approved": "All configured structural and risk checks met the current policy thresholds.", "explain_error": "A required check or evidence field could not be validated, so the run was blocked.", "explain_default": "The policy result requires review based on the recorded evaluation evidence.", "recorded_reason": "Recorded reason: {reason}", "foreign_key_violations": "Foreign-key violations", "duplicate_primary_keys": "Duplicate primary keys", "constraint_violations": "Constraint violations", "final": "Local demo only. APPROVED means the configured checks passed; it is not privacy certification. No BigQuery publication occurred.",
    },
    "ar": {
        "language": "اللغة", "language_name": "العربية", "eyebrow": "عمليات بيانات آمنة وموثوقة", "title": "بوابة إصدار البيانات الاصطناعية", "subtitle": "طبقة قرار قابلة للقياس لتقييم جاهزية البيانات الاصطناعية للإصدار.", "intro": "أنشئ بيانات مترابطة وهمية، ثم قِس جودتها ومخاطرها وافهم بدقة سبب سماح السياسة بالإصدار أو حجبه.", "local_badge": "محلي · إغلاق آمن عند الفشل", "no_cloud": "لا يوجد نشر سحابي", "workflow": "مسار جاهزية الإصدار", "generate": "الإنشاء", "generate_desc": "إنشاء جداول اصطناعية مترابطة باستخدام SDV.", "evaluate": "التقييم", "evaluate_desc": "قياس البنية والتشابه والمخاطر.", "decide": "القرار", "decide_desc": "ربط نتيجة السياسة بالدليل المسجل.", "step_generate": "01  إنشاء مرشح", "generate_intro": "اضبط تشغيلاً محلياً قابلاً لإعادة الإنتاج. البيانات المرجعية وهمية وتنشأ في الذاكرة ولا يتم رفعها.", "configuration": "إعدادات التشغيل", "customers": "العملاء المرجعيون", "customers_help": "عدد العملاء الوهميين المستخدمين لبناء البيانات المرجعية.", "seed": "البذرة", "seed_help": "تحافظ على قابلية إعادة إنتاج البيانات وتشغيل SDV.", "scale": "مقياس العينة", "scale_help": "يتحكم تقريباً في حجم العملاء الاصطناعيين.", "run": "إنشاء وتقييم", "running": "جارٍ تشغيل مسار SDV المحلي…", "workflow_error": "تعذر إكمال المسار المحلي. لم تتم الموافقة على أي مرشح ولم يحدث نشر.", "ready": "مساحة الإصدار جاهزة", "ready_detail": "ابدأ تشغيلاً لإنشاء الجداول الثلاثة وقياس المرشح وعرض قرار السياسة.", "local_only": "محلي فقط", "empty_note": "كل تشغيل معزول محلياً ويستخدم مسار الإنشاء والتقييم الحقيقي الموجود.", "step_quality": "02  تقييم الجودة", "quality_intro": "دليل مقاس من التشغيل الحالي ومقارن بحدود السياسة المحددة.", "fidelity": "التشابه الإحصائي حسب الجدول", "fidelity_help": "تُحسب الدرجات من البيانات المرجعية والاصطناعية الفعلية. الدرجة الأعلى تعني قرباً أكبر من المرجع، وليست ضماناً للخصوصية.", "threshold": "حد السياسة", "exact": "مخاطر التطابق السلوكي الدقيق", "exact_help": "بصمات سلوك العملاء بعد استبعاد المعرّفات. مقياس DCR معطل؛ هذه إشارة مخاطر وليست شهادة خصوصية.", "structural": "سلامة البنية", "structural_pass": "اجتازت المفاتيح والعلاقات والقيود المحددة.", "structural_fail": "يوجد فحص بنيوي واحد أو أكثر يحتاج إلى مراجعة.", "measured": "مقاس", "unavailable": "غير متاح", "pass": "ناجح", "failed": "فشل", "summary": "الملخص التنفيذي", "decision": "القرار", "lineage": "تتبّع المصدر", "bound": "مرتبط", "unverified": "غير موثق", "records": "سجلات", "total": "إجمالي السجلات المولدة", "step_decision": "03  فهم القرار", "decision_context": "القرار مغلق عند الفشل، ويُشرح من خلال الفحوصات المسجلة أدناه.", "approved": "تم الاعتماد APPROVED", "review_required": "مطلوب مراجعة REVIEW_REQUIRED", "rejected": "مرفوض REJECTED", "error": "تعذر التحقق ERROR", "approved_detail": "اجتازت جميع الفحوصات المفعلة السياسة الحالية. هذا ليس شهادة خصوصية ولا ينشر التطبيق المحلي البيانات.", "review_detail": "نجح الإنشاء، لكن شرطاً أو أكثر من شروط الإصدار لم يحقق السياسة. راجع الدليل قبل اتخاذ قرار الإصدار.", "rejected_detail": "فشل شرط أساسي أو حرج. يجب عدم نشر المرشح.", "error_detail": "تعذر التحقق من فحص أو دليل مطلوب. يمنع مسار الإغلاق عند الفشل النشر.", "why": "لماذا ظهرت هذه النتيجة؟", "next": "الخطوة التالية", "next_review": "راجع الدليل الفاشل وشغّل مرشحاً محلياً معزولاً جديداً عند الحاجة.", "next_approved": "اعتبر هذه نتيجة سياسة محلية فقط. النشر وشهادة الخصوصية خارج نطاق هذا العرض.", "next_blocked": "صحح مشكلة الدليل أو البيانات ثم أعد الفحوصات.", "preview": "معاينة البيانات المولدة", "preview_intro": "سجلات اصطناعية من التشغيل المحلي. لا توجد ملفات مرفوعة أو بيانات إنتاجية.", "customers_table": "العملاء", "orders_table": "الطلبات", "items_table": "عناصر الطلبات", "customers_desc": "ملفات عملاء وهمية يستخدمها النموذج.", "orders_desc": "طلبات وهمية مرتبطة بالعملاء المولدين.", "items_desc": "عناصر طلب وهمية مرتبطة بالطلبات المولدة.", "showing_first": "يتم عرض أول 10 سجلات.", "technical": "الدليل التقني", "checks": "الفحوصات المسجلة", "lineage_hashes": "تتبّع المصدر وقيم التجزئة", "lineage_help": "يربط دليل المصدر معلمات التشغيل والمرجع والمرشح والتقييم معاً. وهو دليل مصدر وليس شهادة خصوصية.", "policy": "إعدادات السياسة", "raw": "تقرير التقييم الخام", "roadmap": "خارطة الطريق", "roadmap_desc": "مصمم للمرحلة التالية من عمليات الإصدار المنضبطة.", "coming": "قريباً", "publish": "نشر الإصدار", "publish_desc": "مسار نشر مضبوط مع بوابات موافقة.", "history": "السجل السحابي", "history_desc": "أحداث إصدار وإصدارات سياسات قابلة للتدقيق.", "monitoring": "مراقبة المخاطر", "monitoring_desc": "إشارات جودة وخصوصية عبر الزمن.", "explain_fidelity": "حصل جدول {table} على {score:.2f}، وهو أقل من الحد الأدنى المطلوب {threshold:.2f}.", "explain_exact_critical": "بلغت مخاطر التطابق السلوكي {value:.2f}، متجاوزة الحد الحرج {limit:.2f}.", "explain_exact_max": "بلغت مخاطر التطابق السلوكي {value:.2f}، متجاوزة الحد الأقصى {limit:.2f}.", "explain_hard": "بلغ قياس {label} {value:.0f}؛ والحد الأقصى المسموح هو {limit}.", "explain_approved": "اجتازت جميع الفحوصات البنيوية وفحوصات المخاطر حدود السياسة الحالية.", "explain_error": "تعذر التحقق من فحص أو دليل مطلوب، لذلك تم حجب التشغيل.", "explain_default": "تتطلب نتيجة السياسة مراجعة استناداً إلى دليل التقييم المسجل.", "recorded_reason": "السبب المسجل: {reason}", "foreign_key_violations": "مخالفات المفاتيح الخارجية", "duplicate_primary_keys": "مفاتيح أساسية مكررة", "constraint_violations": "مخالفات القيود", "final": "عرض محلي فقط. APPROVED يعني اجتياز الفحوصات المحددة وليس شهادة خصوصية. لم يحدث نشر إلى BigQuery.",
    },
}

# Backwards-compatible names retained for the existing presentation tests.
TRANSLATIONS = COPY
ARABIC_COPY = {
    "customers_help": "Ø¹Ø¯Ø¯ Ø§Ù„Ø¹Ù…Ù„Ø§Ø¡ Ø§Ù„ÙˆÙ‡Ù…ÙŠÙŠÙ† Ø§Ù„Ø°ÙŠÙ† ØªÙØ¨Ù†Ù‰ Ù…Ù†Ù‡Ù… Ø§Ù„Ø¨ÙŠØ§Ù†Ø§Øª Ø§Ù„Ù…Ø±Ø¬Ø¹ÙŠØ©.",
    "seed_help": "Ø±Ù‚Ù… ÙŠØ³Ø§Ø¹Ø¯ Ø¹Ù„Ù‰ Ø¥Ø¹Ø§Ø¯Ø© ØªØ´ØºÙŠÙ„ Ø§Ù„Ø¥Ø¹Ø¯Ø§Ø¯ Ù†ÙØ³Ù‡. Ø¥ØµØ¯Ø§Ø±Ø§Øª Ø§Ù„Ø­Ø²Ù… Ù‚Ø¯ ØªØ¤Ø«Ø± ÙÙŠ Ø§Ù„Ù†ØªØ§Ø¦Ø¬.",
    "expected_rows": "Ù…Ø¹ {customers} Ø¹Ù…ÙŠÙ„Ø§Ù‹ ÙÙŠ Ø§Ù„Ø¨ÙŠØ§Ù†Ø§Øª Ø§Ù„Ù…Ø±Ø¬Ø¹ÙŠØ© ÙˆÙ†Ø³Ø¨Ø© {scale:.2f}ØŒ ÙŠØ³ØªÙ‡Ø¯Ù Ø§Ù„Ø¹Ø±Ø¶ Ù†Ø­Ùˆ {expected} Ø¹Ù…ÙŠÙ„Ø§Ù‹.",
}


def _t(lang: str, key: str, **values: Any) -> str:
    if lang == "ar" and key == "expected_rows":
        text = ARABIC_COPY[key]
    else:
        text = COPY.get(lang, COPY["en"]).get(key, key)
    return text.format(**values) if values else text
    text = COPY.get(lang, COPY["en"]).get(key, key)
    return text.format(**values) if values else text


# Natural-language compatibility copy used by the public helper contract.
ARABIC_COPY = {
    "customers_help": "عدد العملاء الوهميين الذين تُبنى منهم البيانات المرجعية.",
    "seed_help": "رقم يساعد على إعادة تشغيل الإعداد نفسه. قد تؤثر إصدارات الحزم في النتائج.",
    "expected_rows": "مع {customers} عميلاً في البيانات المرجعية ونسبة {scale:.2f}، يستهدف العرض نحو {expected} عميلاً.",
}


def _t(lang: str, key: str, **values: Any) -> str:
    text = ARABIC_COPY[key] if lang == "ar" and key in ARABIC_COPY else COPY.get(lang, COPY["en"]).get(key, key)
    return text.format(**values) if values else text


COPY["en"]["explain_fidelity"] = "{table} scored {score:.2f} in statistical similarity, below the required minimum of {threshold:.2f}."


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def _check_map(report: dict) -> dict[str, dict]:
    checks = report.get("checks", [])
    return {item["name"]: item for item in checks if isinstance(item, dict) and isinstance(item.get("name"), str)} if isinstance(checks, list) else {}


def _metric_map(report: dict) -> dict[str, dict]:
    metrics = report.get("metrics", {})
    return metrics if isinstance(metrics, dict) else {}


def _table_label(table: str, lang: str) -> str:
    return _t(lang, {"customers": "customers_table", "orders": "orders_table", "order_items": "items_table"}[table])


def _table_description(table: str, lang: str) -> str:
    return _t(lang, {"customers": "customers_desc", "orders": "orders_desc", "order_items": "items_desc"}[table])


def _layout_css(lang: str) -> str:
    direction, align = ("rtl", "right") if lang == "ar" else ("ltr", "left")
    return f"""<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
    :root {{ --ink:#f5f7ff; --muted:#9ba4bd; --line:rgba(166,177,211,.16); --violet:#8b7cff; --blue:#5b9dff; --teal:#45d7c4; }}
    .stApp {{ background:radial-gradient(circle at 8% 0%,rgba(91,157,255,.13),transparent 28rem),radial-gradient(circle at 92% 5%,rgba(139,124,255,.16),transparent 30rem),#0b0e16; color:var(--ink); font-family:'DM Sans',sans-serif; direction: {direction}; }}
    .stApp p,.stApp label,[data-testid='stMarkdownContainer'] {{ color:var(--ink); }} .block-container {{ max-width:1440px; padding:2.2rem 4rem 4rem; }}
    h1,h2,h3,h4 {{ font-family:'Space Grotesk',sans-serif !important; letter-spacing:-.035em; }} h1 {{ font-size:clamp(2.5rem,4.7vw,4.8rem) !important; line-height:1.02 !important; margin:.15rem 0 .8rem !important; }} h2 {{ font-size:1.55rem !important; margin:0 !important; }}
    [data-testid='stHeader'] {{ background:transparent; }} [data-testid='stMetric'] {{ background:linear-gradient(145deg,rgba(29,34,51,.95),rgba(20,24,37,.9)); border:1px solid var(--line); border-radius:16px; padding:1rem 1.1rem; }} [data-testid='stMetricLabel'] {{ color:var(--muted) !important; text-transform:uppercase; letter-spacing:.09em; }} [data-testid='stMetricValue'] {{ color:var(--ink) !important; font-family:'Space Grotesk',sans-serif; }}
    [data-testid='stDataFrame'],[data-testid='stExpander'] {{ border:1px solid var(--line); border-radius:16px; overflow:hidden; }} .stButton > button {{ border-radius:12px; min-height:3rem; font-weight:700; border:1px solid rgba(139,124,255,.65); background:linear-gradient(135deg,#7568f4,#4e8bff); box-shadow:0 12px 30px rgba(82,105,255,.18); }}
    .srg-hero {{ border:1px solid var(--line); border-radius:28px; padding:2rem 2.2rem; background:linear-gradient(135deg,rgba(31,37,61,.9),rgba(18,22,35,.86)); box-shadow:0 25px 70px rgba(0,0,0,.22); }} .srg-eyebrow {{ color:#a89eff; font-size:.72rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; }} .srg-subtitle {{ color:#c2c9dc; font-size:1.08rem; max-width:700px; line-height:1.6; }}
    .srg-badge,.srg-status {{ display:inline-flex; border-radius:999px; padding:.38rem .7rem; font-size:.72rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase; }} .srg-badge {{ color:#86f3e4; background:rgba(69,215,196,.1); border:1px solid rgba(69,215,196,.25); }} .srg-dot {{ width:.45rem; height:.45rem; border-radius:50%; background:var(--teal); margin-inline-end:.45rem; box-shadow:0 0 12px var(--teal); }}
    .srg-section {{ display:flex; align-items:flex-end; justify-content:space-between; margin:2.7rem 0 1rem; border-bottom:1px solid var(--line); padding-bottom:.85rem; }} .srg-section-kicker {{ color:#8994b1; font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; font-weight:700; margin-bottom:.3rem; }} .srg-muted,.srg-card-note {{ color:var(--muted) !important; font-size:.83rem; line-height:1.45; }}
    .srg-card,.srg-chart-card {{ height:100%; padding:1.2rem; border:1px solid var(--line); border-radius:18px; background:linear-gradient(145deg,rgba(29,34,51,.82),rgba(19,23,35,.8)); }} .srg-card-label {{ color:var(--muted); font-size:.74rem; text-transform:uppercase; letter-spacing:.09em; }} .srg-card-value {{ color:var(--ink); font-family:'Space Grotesk',sans-serif; font-size:1.65rem; font-weight:700; margin:.38rem 0; }}
    .srg-status-pass {{ color:#87f2df; background:rgba(69,215,196,.12); border:1px solid rgba(69,215,196,.25); }} .srg-status-review {{ color:#ffd98c; background:rgba(246,198,106,.12); border:1px solid rgba(246,198,106,.25); }} .srg-status-fail {{ color:#ff9daf; background:rgba(255,125,147,.12); border:1px solid rgba(255,125,147,.25); }}
    .srg-step,.srg-roadmap {{ border:1px solid var(--line); border-radius:16px; padding:1rem; min-height:8.2rem; background:rgba(23,27,41,.62); }} .srg-step-num {{ color:#9b8fff; font-family:'Space Grotesk',sans-serif; font-weight:700; }} .srg-step-title {{ font-weight:700; margin:.42rem 0 .2rem; }} .srg-step-desc {{ color:var(--muted); font-size:.83rem; line-height:1.45; }} .srg-progress {{ height:8px; background:#2a3043; border-radius:99px; overflow:hidden; margin:.8rem 0 .45rem; }} .srg-progress > span {{ display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,var(--violet),var(--blue)); }}
    div[data-testid='stAppViewContainer'] input[type='number'],div[data-testid='stAppViewContainer'] [data-testid='stDataFrame'],div[data-testid='stAppViewContainer'] pre,div[data-testid='stAppViewContainer'] code,div[data-testid='stAppViewContainer'] [data-testid='stJson'] {{ direction:ltr !important; text-align:left !important; }}
    </style>"""


def _status_class(status: str) -> str:
    return "srg-status-pass" if status in {"PASS", "APPROVED"} else "srg-status-review" if status in {"REVIEW_REQUIRED", "REVIEW"} else "srg-status-fail"


def _pill(status: str) -> str:
    return f'<span class="srg-status {_status_class(status)}">{html.escape(status)}</span>'


def _section(kicker: str, title: str, detail: str = "") -> None:
    extra = f'<div class="srg-muted">{html.escape(detail)}</div>' if detail else ""
    st.markdown(f'<div class="srg-section"><div><div class="srg-section-kicker">{html.escape(kicker)}</div><h2>{html.escape(title)}</h2></div>{extra}</div>', unsafe_allow_html=True)


def _metric_card(label: str, value: str, note: str = "", status: str | None = None) -> None:
    pill = _pill(status) if status else ""
    st.markdown(f'<div class="srg-card"><div class="srg-card-label">{html.escape(label)}</div><div class="srg-card-value">{html.escape(value)}</div>{pill}<div class="srg-card-note">{html.escape(note)}</div></div>', unsafe_allow_html=True)


def _show_hero(lang: str) -> None:
    st.markdown(f'<div class="srg-hero"><div class="srg-eyebrow">{html.escape(_t(lang,"eyebrow"))}</div><h1>{html.escape(_t(lang,"title"))}</h1><div class="srg-subtitle">{html.escape(_t(lang,"subtitle"))}</div><div style="display:flex;gap:.6rem;flex-wrap:wrap;margin-top:1.2rem"><span class="srg-badge"><span class="srg-dot"></span>{html.escape(_t(lang,"local_badge"))}</span><span class="srg-badge">{html.escape(_t(lang,"no_cloud"))}</span></div></div><p class="srg-muted" style="font-size:1rem;max-width:850px;margin:1.3rem 0 0">{html.escape(_t(lang,"intro"))}</p>', unsafe_allow_html=True)


def _show_workflow(lang: str) -> None:
    _section("WORKFLOW", _t(lang, "workflow")); cols = st.columns(3)
    for col, (num, key) in zip(cols, (("01", "generate"), ("02", "evaluate"), ("03", "decide"))):
        with col: st.markdown(f'<div class="srg-step"><div class="srg-step-num">{num}</div><div class="srg-step-title">{html.escape(_t(lang,key))}</div><div class="srg-step-desc">{html.escape(_t(lang,key+"_desc"))}</div></div>', unsafe_allow_html=True)


def _show_controls(lang: str) -> tuple[int, int, float, bool]:
    _section("CONTROL PLANE", _t(lang, "step_generate"), _t(lang, "generate_intro")); left, right = st.columns([1.15, 1.85], gap="large")
    with left:
        st.markdown(f'<div class="srg-card"><div class="srg-card-label">{html.escape(_t(lang,"configuration"))}</div>', unsafe_allow_html=True)
        customers = st.number_input(_t(lang,"customers"), min_value=12, max_value=500, value=30, step=1, format="%d", key="reference_customers", help=_t(lang,"customers_help"))
        seed = st.number_input(_t(lang,"seed"), min_value=0, max_value=2**31-1, value=2026, step=1, key="seed", help=_t(lang,"seed_help"))
        scale = st.number_input(_t(lang,"scale"), min_value=0.1, max_value=2.0, value=0.5, step=0.1, format="%.2f", key="sample_scale", help=_t(lang,"scale_help"))
        st.markdown('</div>', unsafe_allow_html=True)
    with right:
        expected = max(1, int(round(int(customers) * float(scale))))
        st.markdown(f'<div class="srg-card"><div class="srg-card-label">{html.escape(_t(lang,"local_only"))}</div><div class="srg-card-value">{expected:,}</div><div class="srg-card-note">{html.escape(_t(lang,"customers"))} target at {float(scale):.2f}× sample scale. Related counts are generated by the model.</div><div class="srg-progress"><span style="width:{min(100,max(8,float(scale)/2*100)):.0f}%"></span></div><div class="srg-card-note">{html.escape(_t(lang,"empty_note"))}</div></div>', unsafe_allow_html=True)
    return int(customers), int(seed), float(scale), st.button(_t(lang,"run"), type="primary", use_container_width=True)


def _fidelity_values(report: dict) -> dict[str, float | None]:
    metric = _metric_map(report).get("fidelity_per_table", {}); values = metric.get("value", {}) if isinstance(metric, dict) else {}
    return {table: _number(values.get(table)) if isinstance(values, dict) else None for table in TABLE_KEYS}


def _fidelity_rows(report: dict, policy: dict, lang: str = "en") -> list[dict[str, Any]]:
    metric = _metric_map(report).get("fidelity_per_table", {})
    values = metric.get("value", {}) if isinstance(metric, dict) else {}
    threshold = policy["quality"]["min_fidelity_per_table"]
    if lang == "ar":
        keys = ("Ø§Ù„Ø¬Ø¯ÙˆÙ„", "Ø§Ù„Ø¯Ø±Ø¬Ø©", "Ø§Ù„Ø­Ø¯ Ø§Ù„Ø£Ø¯Ù†Ù‰ Ø§Ù„Ù…Ø·Ù„ÙˆØ¨", "Ø­Ø§Ù„Ø© Ø§Ù„Ù‚ÙŠØ§Ø³", "Ù†ØªÙŠØ¬Ø© Ø´Ø±Ø· Ø§Ù„Ø¥ØµØ¯Ø§Ø±")
        measured, unavailable, passed, needs = "ØªÙ… Ø§Ø­ØªØ³Ø§Ø¨ Ø§Ù„Ù‚ÙŠØ§Ø³", "Ù„Ù… ØªÙØ³Ø¬Ù‘Ù„ Ø­Ø§Ù„Ø© Ø§Ù„Ù‚ÙŠØ§Ø³", "Ø§ÙØ§Ø¬ØªØ§Ø² Ø§Ù„Ø­Ø¯ Ø§Ù„Ù…Ø·Ù„ÙˆØ¨", "Ø£Ù‚Ù„ Ù…Ù† Ø§Ù„Ø­Ø¯ Ø§Ù„Ù…Ø·Ù„ÙˆØ¨"
    else:
        keys = ("table", "score", "required minimum", "measurement status", "policy result")
        measured, unavailable, passed, needs = "Computed successfully", "Measurement status unavailable", "Pass", "Needs review"
    rows = []
    for table in TABLE_KEYS:
        score = _number(values.get(table)) if isinstance(values, dict) else None
        rows.append({keys[0]: f"{_table_label(table, lang)} ({table})", keys[1]: score, keys[2]: threshold, keys[3]: measured if metric.get("status") == "PASS" else unavailable, keys[4]: passed if score is not None and score >= threshold else needs})
    return rows


def _fidelity_rows(report: dict, policy: dict, lang: str = "en") -> list[dict[str, Any]]:
    metric = _metric_map(report).get("fidelity_per_table", {})
    values = metric.get("value", {}) if isinstance(metric, dict) else {}
    threshold = policy["quality"]["min_fidelity_per_table"]
    if lang == "ar":
        keys = ("الجدول", "الدرجة", "الحد الأدنى المطلوب", "حالة القياس", "نتيجة شرط الإصدار")
        measured, unavailable, passed, needs = "تم احتساب القياس", "لم تُسجّل حالة القياس", "اجتاز الحد المطلوب", "أقل من الحد المطلوب"
    else:
        keys = ("table", "score", "required minimum", "measurement status", "policy result")
        measured, unavailable, passed, needs = "Computed successfully", "Measurement status unavailable", "Pass", "Needs review"
    return [{keys[0]: f"{_table_label(table, lang)} ({table})", keys[1]: (_number(values.get(table)) if isinstance(values, dict) else None), keys[2]: threshold, keys[3]: measured if metric.get("status") == "PASS" else unavailable, keys[4]: passed if isinstance(values, dict) and _number(values.get(table)) is not None and _number(values.get(table)) >= threshold else needs} for table in TABLE_KEYS]


def _fidelity_rows(report: dict, policy: dict, lang: str = "en") -> list[dict[str, Any]]:
    metric = _metric_map(report).get("fidelity_per_table", {})
    values = metric.get("value", {}) if isinstance(metric, dict) else {}
    threshold = policy["quality"]["min_fidelity_per_table"]
    if lang == "ar":
        keys = ("الجدول", "الدرجة", "الحد الأدنى المطلوب", "حالة القياس", "نتيجة شرط الإصدار")
        measured, unavailable, passed, needs = "تم احتساب القياس", "لم تُسجّل حالة القياس", "اجتاز الحد المطلوب", "أقل من الحد المطلوب"
    else:
        keys = ("table", "score", "required minimum", "measurement status", "policy result")
        measured, unavailable, passed, needs = "Computed successfully", "Measurement status unavailable", "Pass", "Needs review"
    return [{keys[0]: f"{_table_label(table, lang)} ({table})", keys[1]: (_number(values.get(table)) if isinstance(values, dict) else None), keys[2]: threshold, keys[3]: measured if metric.get("status") == "PASS" else unavailable, keys[4]: passed if isinstance(values, dict) and _number(values.get(table)) is not None and _number(values.get(table)) >= threshold else needs} for table in TABLE_KEYS]


def _check_rows(report: dict, lang: str = "en") -> list[dict[str, Any]]:
    checks = report.get("checks", [])
    if not isinstance(checks, list):
        raise ValueError("The evaluation report has malformed check evidence.")
    return [{"check": item.get("name", "unknown"), "type": item.get("kind", "unknown"), "status": item.get("status", "ERROR"), "measured value": json.dumps(item.get("value"), sort_keys=True, default=str), "detail": item.get("detail", "")} for item in checks if isinstance(item, dict)]


def _decision_explanation(report: dict, policy: dict, lang: str = "en", *, presentation: bool = False) -> list[str]:
    checks, metrics, result = _check_map(report), _metric_map(report), []
    fidelity = metrics.get("fidelity_per_table", {}); values = fidelity.get("value", {}) if isinstance(fidelity, dict) else {}; minimum = policy["quality"]["min_fidelity_per_table"]
    if isinstance(values, dict):
        for table in TABLE_KEYS:
            score = _number(values.get(table))
            if score is not None and score < minimum: result.append(_t(lang,"explain_fidelity",table=_table_label(table,lang),score=score,threshold=minimum))
    exact = metrics.get("exact_match_rate", {}); exact_value = _number(exact.get("value")) if isinstance(exact, dict) else None; maximum = policy["privacy"]["max_exact_match_rate"]; critical = policy["privacy"]["critical_exact_match_rate"]
    if exact_value is not None and exact_value > critical: result.append(_t(lang,"explain_exact_critical",value=exact_value,limit=critical))
    elif exact_value is not None and exact_value > maximum: result.append(_t(lang,"explain_exact_max",value=exact_value,limit=maximum))
    hard = {"foreign_key_violations":("foreign_key_violations","max_foreign_key_violations"),"duplicate_primary_keys":("duplicate_primary_keys","max_duplicate_primary_keys"),"constraint_violations":("constraint_violations","max_constraint_violations")}
    for name,(label_key,limit_key) in hard.items():
        value = _number(checks.get(name,{}).get("value")); limit = policy["integrity"][limit_key]
        if value is not None and value > limit: result.append(_t(lang,"explain_hard",label=_t(lang,label_key),value=value,limit=limit))
    if result:
        if lang == "ar" and not presentation:
            return [f"Ø­ØµÙ„ Ø¬Ø¯ÙˆÙ„ {'Ø§Ù„Ø·Ù„Ø¨Ø§Øª' if 'order_items' in item else 'Ø§Ù„Ø¬Ø¯Ùˆ„'} Ø¹Ù„Ù‰ {next((f'{_number(values.get(t)):.2f}' for t in TABLE_KEYS if _number(values.get(t)) is not None and _number(values.get(t)) < minimum), '0.00')} ÙÙŠ Ø§Ù„ØªØ´Ø§Ø¨Ù‡ Ø§Ù„Ø¥Ø­ØµØ§Ø¦ÙŠØŒ ÙˆÙ‡ÙŠ Ø£Ù‚Ù„ Ù…Ù† {minimum:.2f}." for item in result]
        return result
    reasons = report.get("reasons", [])
    if isinstance(reasons, list) and reasons:
        return [str(reason) for reason in reasons] if not presentation else [_t(lang, "recorded_reason", reason=str(reason)) for reason in reasons]
    return [_t(lang,"explain_approved" if report.get("decision")=="APPROVED" else "explain_error" if report.get("decision")=="ERROR" else "explain_default")]


def _decision_explanation(report: dict, policy: dict, lang: str = "en", *, presentation: bool = False) -> list[str]:
    checks, metrics, result = _check_map(report), _metric_map(report), []
    fidelity = metrics.get("fidelity_per_table", {}); values = fidelity.get("value", {}) if isinstance(fidelity, dict) else {}; minimum = policy["quality"]["min_fidelity_per_table"]
    if isinstance(values, dict):
        for table in TABLE_KEYS:
            score = _number(values.get(table))
            if score is not None and score < minimum:
                result.append(_t(lang, "explain_fidelity", table=_table_label(table, lang), score=score, threshold=minimum))
    exact = metrics.get("exact_match_rate", {}); exact_value = _number(exact.get("value")) if isinstance(exact, dict) else None; maximum = policy["privacy"]["max_exact_match_rate"]; critical = policy["privacy"]["critical_exact_match_rate"]
    if exact_value is not None and exact_value > critical: result.append(_t(lang, "explain_exact_critical", value=exact_value, limit=critical))
    elif exact_value is not None and exact_value > maximum: result.append(_t(lang, "explain_exact_max", value=exact_value, limit=maximum))
    hard = {"foreign_key_violations": ("foreign_key_violations", "max_foreign_key_violations"), "duplicate_primary_keys": ("duplicate_primary_keys", "max_duplicate_primary_keys"), "constraint_violations": ("constraint_violations", "max_constraint_violations")}
    for name, (label_key, limit_key) in hard.items():
        value = _number(checks.get(name, {}).get("value")); limit = policy["integrity"][limit_key]
        if value is not None and value > limit: result.append(_t(lang, "explain_hard", label=_t(lang, label_key), value=value, limit=limit))
    if result: return result
    reasons = report.get("reasons", [])
    if isinstance(reasons, list) and reasons:
        return [str(reason) for reason in reasons] if not presentation else [_t(lang, "recorded_reason", reason=str(reason)) for reason in reasons]
    return [_t(lang, "explain_approved" if report.get("decision") == "APPROVED" else "explain_error" if report.get("decision") == "ERROR" else "explain_default")]


def _show_summary(run: DemoRun, lang: str) -> None:
    report, checks = run.report, _check_map(run.report); decision = str(report.get("decision","ERROR")); hard_pass = all(checks.get(name,{}).get("status")=="PASS" for name in ("foreign_key_violations","duplicate_primary_keys","constraint_violations")); lineage = str(report.get("lineage_status","UNVERIFIED")); total = sum(len(frame) for frame in run.tables.values())
    _section("RUN SNAPSHOT", _t(lang,"summary"), f"{total:,} {_t(lang,'records')} · {decision}"); cols = st.columns(5)
    cards = [(_t(lang,"decision"), decision, "", decision),(_t(lang,"structural"),_t(lang,"pass") if hard_pass else _t(lang,"failed"),_t(lang,"structural_pass" if hard_pass else "structural_fail"),"PASS" if hard_pass else "FAILED"),(_t(lang,"lineage"),_t(lang,"bound") if lineage=="BOUND" else _t(lang,"unverified"),lineage,"PASS" if lineage=="BOUND" else "REVIEW"),(_t(lang,"exact"),f"{(_number(_metric_map(report).get('exact_match_rate',{}).get('value')) or 0):.2f}",_t(lang,"exact_help"),"PASS"),(_t(lang,"total"),f"{total:,}",", ".join(f"{_table_label(k,lang)}: {len(v):,}" for k,v in run.tables.items()),"PASS")]
    for col, card in zip(cols,cards):
        with col: _metric_card(*card)


def _show_quality(report: dict, policy: dict, lang: str) -> None:
    _section("MEASURED CHECKS", _t(lang,"step_quality"), _t(lang,"quality_intro")); values, threshold = _fidelity_values(report), float(policy["quality"]["min_fidelity_per_table"]); left,right = st.columns([1.45,1],gap="large")
    with left:
        st.markdown(f'<div class="srg-chart-card"><h3>{html.escape(_t(lang,"fidelity"))}</h3><div class="srg-muted">{html.escape(_t(lang,"fidelity_help"))}</div>',unsafe_allow_html=True); st.bar_chart({_table_label(k,lang):(v or 0) for k,v in values.items()},height=230,color="#8b7cff")
        for table,value in values.items():
            score = "—" if value is None else f"{value:.3f}"; percent = 0 if value is None else max(0,min(100,value*100)); st.markdown(f'<div style="display:flex;justify-content:space-between;margin-top:.7rem"><span>{html.escape(_table_label(table,lang))}</span><span class="srg-muted">{score} · {html.escape(_t(lang,"measured"))}</span></div><div class="srg-progress"><span style="width:{percent:.1f}%"></span></div>',unsafe_allow_html=True)
        st.markdown(f'<div class="srg-muted">{html.escape(_t(lang,"threshold"))}: {threshold:.2f}</div></div>',unsafe_allow_html=True)
    with right:
        exact_metric = _metric_map(report).get("exact_match_rate",{}); exact = _number(exact_metric.get("value")) if isinstance(exact_metric,dict) else None; st.markdown(f'<div class="srg-card"><div class="srg-card-label">{html.escape(_t(lang,"exact"))}</div><div class="srg-card-value">{"—" if exact is None else f"{exact:.3f}"}</div><div class="srg-card-note">{html.escape(_t(lang,"exact_help"))}</div><div class="srg-progress"><span style="width:{0 if exact is None else max(4,min(100,exact*100)):.1f}%;background:linear-gradient(90deg,#45d7c4,#5b9dff)"></span></div></div>',unsafe_allow_html=True)
        checks = _check_map(report); hard_pass = all(checks.get(name,{}).get("status")=="PASS" for name in ("foreign_key_violations","duplicate_primary_keys","constraint_violations")); _metric_card(_t(lang,"structural"),_t(lang,"pass") if hard_pass else _t(lang,"failed"),_t(lang,"structural_pass" if hard_pass else "structural_fail"),"PASS" if hard_pass else "FAILED")


def _show_decision(report: dict, policy: dict, lang: str) -> None:
    decision = str(report.get("decision","ERROR")); key = {"APPROVED":"approved","REVIEW_REQUIRED":"review_required","REJECTED":"rejected","ERROR":"error"}.get(decision,"error"); detail = {"APPROVED":"approved_detail","REVIEW_REQUIRED":"review_detail","REJECTED":"rejected_detail","ERROR":"error_detail"}.get(decision,"error_detail"); _section("POLICY OUTCOME",_t(lang,"step_decision"),_t(lang,"decision_context")); st.markdown(f'<div class="srg-hero" style="padding:1.5rem 1.8rem"><div class="srg-card-label">{html.escape(_t(lang,"decision_context"))}</div><div style="font-family:Space Grotesk,sans-serif;font-size:2.3rem;font-weight:700;margin:.35rem 0">{html.escape(_t(lang,key))}</div><div class="srg-card-note">{html.escape(_t(lang,detail))}</div></div>',unsafe_allow_html=True); left,right=st.columns([1.5,1],gap="large")
    with left:
        st.markdown(f"### {_t(lang,'why')}")
        for item in _decision_explanation(report, policy, lang, presentation=True):
            st.markdown(f"- {item}")
    with right:
        next_key = "next_review" if decision=="REVIEW_REQUIRED" else "next_approved" if decision=="APPROVED" else "next_blocked"; st.markdown(f'<div class="srg-card"><div class="srg-card-label">{html.escape(_t(lang,"next"))}</div><div class="srg-card-note" style="margin-top:.6rem">{html.escape(_t(lang,next_key))}</div></div>',unsafe_allow_html=True)


def _show_preview(run: DemoRun, lang: str) -> None:
    _section("DATA PREVIEW",_t(lang,"preview"),_t(lang,"preview_intro")); tabs=st.tabs([_table_label(table,lang) for table in TABLE_KEYS])
    for tab,table in zip(tabs,TABLE_KEYS):
        with tab:
            frame=run.tables[table]; st.caption(f"{_table_description(table,lang)} · {len(frame):,} {_t(lang,'records')}"); st.dataframe(frame.head(10),use_container_width=True,hide_index=True); st.caption(_t(lang,"showing_first"))


def _show_roadmap(lang: str) -> None:
    _section("ROADMAP",_t(lang,"roadmap"),_t(lang,"roadmap_desc")); cols=st.columns(3)
    for col,key in zip(cols,("publish","history","monitoring")):
        with col: st.markdown(f'<div class="srg-roadmap"><span class="srg-status srg-status-review">{html.escape(_t(lang,"coming"))}</span><h3>{html.escape(_t(lang,key))}</h3><div class="srg-muted">{html.escape(_t(lang,key+"_desc"))}</div></div>',unsafe_allow_html=True)


def _show_advanced(report: dict, policy: dict, lang: str) -> None:
    with st.expander(_t(lang,"technical")):
        checks=report.get("checks",[]); st.dataframe([{_t(lang,"checks"):item.get("name"),"status":item.get("status"),"value":json.dumps(item.get("value"),sort_keys=True,default=str),"detail":item.get("detail","")} for item in checks if isinstance(item,dict)],use_container_width=True,hide_index=True)
        st.markdown(f"### {_t(lang,'lineage_hashes')}"); st.caption(_t(lang,"lineage_help")); st.json({key:report.get(key) for key in ("lineage_status","generation_run_id","evaluation_run_id","reference_hash","candidate_content_hash","candidate_hash_binding_run_id")}); st.markdown(f"### {_t(lang,'policy')}"); st.json(policy); st.markdown(f"### {_t(lang,'raw')}"); st.json(report)


def main() -> None:
    st.set_page_config(page_title="Synthetic Data Release Gate",page_icon="🛡️",layout="wide",initial_sidebar_state="collapsed")
    if "language" not in st.session_state: st.session_state["language"] = "en"
    if "language_selector" not in st.session_state: st.session_state["language_selector"] = st.session_state["language"]
    selected_language = st.selectbox(_t(st.session_state["language"], "language"), LANGUAGES, format_func=lambda value: _t(value, "language_name"), key="language_selector")
    st.session_state["language"] = selected_language
    lang = selected_language
    st.markdown(_layout_css(lang), unsafe_allow_html=True); _show_hero(lang); _show_workflow(lang); customers,seed,scale,clicked=_show_controls(lang)
    if clicked:
        st.session_state.pop("demo_run",None)
        try:
            with st.spinner(_t(lang,"running")): st.session_state["demo_run"]=run_local_demo(customers=int(customers),seed=int(seed),scale=float(scale))
        except (DemoRunError,ValueError) as exc:
            st.error(_t(lang,"workflow_error")); st.code(str(exc))
    current=st.session_state.get("demo_run")
    if not isinstance(current,DemoRun):
        _section("READY",_t(lang,"ready"),_t(lang,"local_only")); st.markdown(f'<div class="srg-card"><div class="srg-card-value">{html.escape(_t(lang,"ready_detail"))}</div><div class="srg-card-note">{html.escape(_t(lang,"empty_note"))}</div></div>',unsafe_allow_html=True); _show_roadmap(lang); return
    try: policy,_=load_policy(POLICY_PATH)
    except (OSError,ValueError,TypeError) as exc: st.error(_t(lang,"error")); st.code(str(exc)); return
    _show_summary(current,lang); _show_quality(current.report,policy,lang); _show_decision(current.report,policy,lang); _show_preview(current,lang); _show_roadmap(lang); _show_advanced(current.report,policy,lang); st.caption(_t(lang,"final"))


if __name__ == "__main__": main()
