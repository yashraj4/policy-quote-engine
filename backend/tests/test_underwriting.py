from decimal import Decimal

import pytest

from app.engine.underwriting import run_underwriting_engine
from app.errors import UnderwritingDeclinedError
from app.schemas import QuoteCreateRequest


def _sample_rate():
    return {
        "id": 1,
        "product_line": "AUTO",
        "state_code": "CA",
        "coverage_tier": "STANDARD",
        "base_annual_rate": "1350.00",
        "regional_hazard_multiplier": "1.1800",
        "min_deductible": 250,
        "max_coverage_limit": 300000,
    }


def test_underwriting_calculates_premium_and_audit_trail():
    req = QuoteCreateRequest(
        applicant_name="Jane Doe",
        applicant_email="jane@example.com",
        applicant_age=34,
        state_code="CA",
        product_line="AUTO",
        coverage_tier="STANDARD",
        deductible=1000,
        credit_tier="EXCELLENT",
        prior_claims_count=0,
        asset_value=Decimal("45000"),
        riders=["ROADSIDE_ASSISTANCE"],
    )
    res = run_underwriting_engine(req, _sample_rate())
    assert res.base_premium == Decimal("1350.00")
    assert res.riders_premium == Decimal("48.00")
    assert res.final_annual_premium > Decimal("0.00")
    assert res.monthly_premium == (res.final_annual_premium / Decimal("12")).quantize(Decimal("0.01"))
    rule_names = {entry.rule_name for entry in res.audit_trail}
    assert "ELIGIBILITY_GATE" in rule_names
    assert "AGE_RISK_FACTOR" in rule_names
    assert "CLAIMS_HISTORY_FACTOR" in rule_names
    assert "CREDIT_TIER_FACTOR" in rule_names
    assert "DEDUCTIBLE_ADJUSTMENT" in rule_names
    assert "RIDER_ROADSIDE_ASSISTANCE" in rule_names


def test_underwriting_declines_excessive_claims():
    req = QuoteCreateRequest(
        applicant_name="High Risk",
        applicant_email="risk@example.com",
        applicant_age=40,
        state_code="CA",
        product_line="AUTO",
        coverage_tier="STANDARD",
        deductible=500,
        credit_tier="GOOD",
        prior_claims_count=5,
        asset_value=Decimal("25000"),
        riders=[],
    )
    with pytest.raises(UnderwritingDeclinedError) as exc_info:
        run_underwriting_engine(req, _sample_rate())
    assert exc_info.value.code == "UNDERWRITING_DECLINED"


def test_underwriting_declines_over_limit_asset():
    req = QuoteCreateRequest(
        applicant_name="Luxury Owner",
        applicant_email="lux@example.com",
        applicant_age=45,
        state_code="CA",
        product_line="AUTO",
        coverage_tier="STANDARD",
        deductible=500,
        credit_tier="EXCELLENT",
        prior_claims_count=0,
        asset_value=Decimal("500000"),
        riders=[],
    )
    with pytest.raises(UnderwritingDeclinedError) as exc_info:
        run_underwriting_engine(req, _sample_rate())
    assert "exceeds tier max coverage limit" in exc_info.value.message
