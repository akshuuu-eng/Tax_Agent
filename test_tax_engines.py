import os
import sys
import tempfile
import json

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.core.country_manager import CountryManager
from src.core.universal_engine import UniversalTaxEngine
from src.agent import AgentOrchestrator, LawSynthesizerAgent
from src.classifier import tag_transactions, train_model
from src.reporter import generate_pdf_report
import pandas as pd


def test_india_engine_does_not_mutate_rules_for_seniors():
    manager = CountryManager()
    india = manager.get_engine("India")
    assert india is not None
    assert india.rules_path is not None

    original_first_limit = india.rules["tax_slabs"]["old"][0]["limit"]
    india.calculate_slab_only(600000, "OLD", age=82)
    assert india.rules["tax_slabs"]["old"][0]["limit"] == original_first_limit


def test_india_housing_inputs_are_numeric():
    manager = CountryManager()
    india = manager.get_engine("India")
    housing_tab = next(t for t in india.get_ui_tabs() if "Housing" in t["tab_name"])
    for comp in housing_tab["components"]:
        assert comp["type"] == "number"


def test_india_cg_exemption_not_double_taxed():
    manager = CountryManager()
    india = manager.get_engine("India")
    res_no_cg = india.compute_tax_liability({"salary": 1000000}, age=30)
    res_exempt_cg = india.compute_tax_liability(
        {"salary": 1000000, "ltcg": 500000},
        age=30,
        interview_deductions_map={"Sec54": 500000},
    )
    assert abs(res_exempt_cg["old_final_tax"] - res_no_cg["old_final_tax"]) < 1e-6
    assert abs(res_exempt_cg["new_final_tax"] - res_no_cg["new_final_tax"]) < 1e-6


def test_india_surcharge_marginal_relief_at_1cr():
    manager = CountryManager()
    india = manager.get_engine("India")
    tax_at_1cr = india.calculate_slabs(10000000, "NEW", 30)
    tax_at_1cr_plus_100 = india.calculate_slabs(10000100, "NEW", 30)
    # Increase in tax+cess should not exceed the extra income (with 4% cess on marginal relief)
    assert (tax_at_1cr_plus_100 - tax_at_1cr) <= 105


def test_usa_engine_loads_json_and_supports_filing_status():
    manager = CountryManager()
    usa = manager.get_engine("USA")
    assert usa is not None
    assert usa.rules_path is not None

    single_res = usa.compute_tax_liability({"salary": 100000}, age=35, user_inputs={"filing_status": "Single"})
    mfj_res = usa.compute_tax_liability({"salary": 100000}, age=35, user_inputs={"filing_status": "Married Filing Jointly"})
    assert mfj_res["new_final_tax"] < single_res["new_final_tax"]


def test_usa_hsa_family_limit_for_mfj():
    manager = CountryManager()
    usa = manager.get_engine("USA")
    res = usa.compute_tax_liability(
        {"salary": 120000},
        age=35,
        user_inputs={"filing_status": "Married Filing Jointly", "hsa": 8000},
    )
    assert res["deductions_breakdown"]["Health Savings Account (HSA)"] == 8000


def test_universal_engine_financial_summary_and_compute():
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump({
            "year": "2026",
            "currency_symbol": "€",
            "tax_slabs": {"new": [{"limit": 20000, "rate": 0.0}, {"limit": None, "rate": 0.25}]},
            "deduction_limits": {"80C": 5000},
        }, tf)
        path = tf.name
    try:
        eng = UniversalTaxEngine("Testland", "€", path)
        df = pd.DataFrame([
            {"Description": "SALARY", "Withdrawal": 0.0, "Deposit": 50000.0, "Tax_Category": "SALARY"}
        ])
        summary = eng.get_financial_summary(df)
        assert summary["salary"] == 50000.0
        res = eng.compute_tax_liability(summary, age=30, user_inputs={"80C": 2000})
        assert res["gross_income"] == 50000.0
        assert res["new_final_tax"] == 7500.0
    finally:
        os.remove(path)


def test_orchestrator_does_not_duplicate_plan():
    sample = {
        "gross_income": 1200000,
        "old_final_tax": 150000,
        "new_final_tax": 90000,
        "deductions_breakdown": {"80C (Investments)": 100000},
    }
    res = AgentOrchestrator(sample).orchestrate()
    assert len(res["thoughts"]) == len(set(res["thoughts"]))


def test_classifier_keeps_uncategorized_confidence_zero_and_direction_aware():
    df = pd.DataFrame([
        {"Description": "SWIGGY ORDER 123", "Withdrawal": 500.0, "Deposit": 0.0},
        {"Description": "RANDOM_UNKNOWN_XYZ_999", "Withdrawal": 100.0, "Deposit": 0.0},
        {"Description": "NEFT OUTGOING RENT", "Withdrawal": 15000.0, "Deposit": 0.0},
        {"Description": "NEFT CLIENT PAYMENT", "Withdrawal": 0.0, "Deposit": 25000.0},
    ])
    tagged = tag_transactions(df)
    assert tagged.loc[0, "Tax_Category"] == "PERSONAL"
    assert tagged.loc[0, "Source"] == "Heuristic"
    if tagged.loc[1, "Tax_Category"] == "UNCATEGORIZED":
        assert tagged.loc[1, "Confidence_Score"] == 0.0
        assert tagged.loc[1, "Source"] == "Unknown"
    assert tagged.loc[2, "Tax_Category"] != "BUSINESS_REV"
    assert tagged.loc[3, "Tax_Category"] == "BUSINESS_REV"


def test_train_model_ignores_uncategorized():
    # Should not raise ValueError even if UNCATEGORIZED is passed
    train_model(["SOME UNKNOWN TXN"], ["UNCATEGORIZED"])


def test_pdf_reporter_handles_emojis_and_rupee_symbol():
    sample_res = {
        "gross_income": 1200000,
        "old_final_tax": 120000,
        "new_final_tax": 90000,
        "deductions_breakdown": {"80C (Investments)": 50000},
        "recommendations": ["🔴 **80C Alert**: Invest ₹1,00,000 to save ~₹30,000."],
    }
    out_path = generate_pdf_report(
        "TestUser", 30, {"salary": 1200000}, sample_res,
        filename="test_report_unicode.pdf", currency_symbol="₹", country="India"
    )
    assert os.path.exists(out_path)
    os.remove(out_path)
