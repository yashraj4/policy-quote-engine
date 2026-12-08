from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class RuleEvaluation:
    rule_name: str
    rule_version: str
    outcome: str  # PASSED | ADJUSTED | DECLINED
    multiplier_applied: Decimal
    premium_delta: Decimal
    rationale: str
    input_snapshot: dict[str, Any]


CREDIT_MULTIPLIERS: dict[str, Decimal] = {
    "EXCELLENT": Decimal("0.8800"),
    "GOOD": Decimal("1.0000"),
    "FAIR": Decimal("1.1800"),
    "POOR": Decimal("1.4200"),
}

DEDUCTIBLE_FACTORS: dict[int, Decimal] = {
    250: Decimal("1.1000"),
    500: Decimal("1.0000"),
    1000: Decimal("0.9000"),
    2500: Decimal("0.8000"),
}

RIDER_ANNUAL_COSTS: dict[str, Decimal] = {
    "ROADSIDE_ASSISTANCE": Decimal("48.00"),
    "RENTAL_REIMBURSEMENT": Decimal("72.00"),
    "FLOOD_ENDORSEMENT": Decimal("240.00"),
    "CYBER_LIABILITY": Decimal("135.00"),
    "UMBRELLA_EXCESS": Decimal("310.00"),
}


def evaluate_eligibility_rule(
    prior_claims_count: int, credit_tier: str, applicant_age: int
) -> RuleEvaluation:
    if prior_claims_count >= 5:
        return RuleEvaluation(
            rule_name="ELIGIBILITY_CLAIMS_THRESHOLD",
            rule_version="1.2.0",
            outcome="DECLINED",
            multiplier_applied=Decimal("1.0000"),
            premium_delta=Decimal("0.00"),
            rationale=(
                f"Applicant has {prior_claims_count} prior claims, exceeding maximum threshold of 4."
            ),
            input_snapshot={
                "prior_claims_count": prior_claims_count,
                "credit_tier": credit_tier,
                "applicant_age": applicant_age,
            },
        )
    if prior_claims_count >= 3 and credit_tier == "POOR":
        return RuleEvaluation(
            rule_name="ELIGIBILITY_COMBINED_RISK",
            rule_version="1.2.0",
            outcome="DECLINED",
            multiplier_applied=Decimal("1.0000"),
            premium_delta=Decimal("0.00"),
            rationale=(
                "Combined high claims frequency (>=3) with POOR credit tier violates underwriting appetite."
            ),
            input_snapshot={
                "prior_claims_count": prior_claims_count,
                "credit_tier": credit_tier,
            },
        )
    return RuleEvaluation(
        rule_name="ELIGIBILITY_GATE",
        rule_version="1.2.0",
        outcome="PASSED",
        multiplier_applied=Decimal("1.0000"),
        premium_delta=Decimal("0.00"),
        rationale="Applicant meets minimum underwriting eligibility criteria.",
        input_snapshot={
            "prior_claims_count": prior_claims_count,
            "credit_tier": credit_tier,
            "applicant_age": applicant_age,
        },
    )


def evaluate_age_rule(applicant_age: int, product_line: str) -> RuleEvaluation:
    if product_line == "AUTO":
        if applicant_age < 25:
            mult = Decimal("1.3000")
            rationale = "Young driver surcharge (+30%) applied for age under 25."
        elif applicant_age >= 65:
            mult = Decimal("1.1200")
            rationale = "Senior driver adjustment (+12%) applied for age 65+."
        else:
            mult = Decimal("0.9600")
            rationale = "Experienced adult driver discount (-4%) applied for ages 25-64."
    else:
        mult = Decimal("1.0000")
        rationale = f"Age factor neutral (1.00x) for {product_line} product line."

    return RuleEvaluation(
        rule_name="AGE_RISK_FACTOR",
        rule_version="1.1.0",
        outcome="ADJUSTED" if mult != Decimal("1.0000") else "PASSED",
        multiplier_applied=mult,
        premium_delta=Decimal("0.00"),
        rationale=rationale,
        input_snapshot={"applicant_age": applicant_age, "product_line": product_line},
    )


def evaluate_claims_rule(prior_claims_count: int) -> RuleEvaluation:
    if prior_claims_count == 0:
        mult = Decimal("0.9200")
        rationale = "Claims-free discount (-8%) applied."
    elif prior_claims_count == 1:
        mult = Decimal("1.1500")
        rationale = "Single prior claim surcharge (+15%) applied."
    elif prior_claims_count == 2:
        mult = Decimal("1.3500")
        rationale = "Two prior claims surcharge (+35%) applied."
    else:
        mult = Decimal("1.6000")
        rationale = f"{prior_claims_count} prior claims high-risk surcharge (+60%) applied."

    return RuleEvaluation(
        rule_name="CLAIMS_HISTORY_FACTOR",
        rule_version="1.0.0",
        outcome="ADJUSTED",
        multiplier_applied=mult,
        premium_delta=Decimal("0.00"),
        rationale=rationale,
        input_snapshot={"prior_claims_count": prior_claims_count},
    )


def evaluate_credit_rule(credit_tier: str) -> RuleEvaluation:
    mult = CREDIT_MULTIPLIERS[credit_tier]
    return RuleEvaluation(
        rule_name="CREDIT_TIER_FACTOR",
        rule_version="1.0.0",
        outcome="ADJUSTED" if mult != Decimal("1.0000") else "PASSED",
        multiplier_applied=mult,
        premium_delta=Decimal("0.00"),
        rationale=f"Credit tier '{credit_tier}' mapped to {mult}x risk multiplier.",
        input_snapshot={"credit_tier": credit_tier},
    )


def evaluate_asset_exposure_rule(asset_value: Decimal, max_coverage_limit: int) -> RuleEvaluation:
    if asset_value > Decimal(max_coverage_limit):
        return RuleEvaluation(
            rule_name="ASSET_EXPOSURE_LIMIT",
            rule_version="1.0.0",
            outcome="DECLINED",
            multiplier_applied=Decimal("1.0000"),
            premium_delta=Decimal("0.00"),
            rationale=(
                f"Insured asset value (${asset_value:,.2f}) exceeds tier max coverage limit "
                f"(${max_coverage_limit:,})."
            ),
            input_snapshot={
                "asset_value": str(asset_value),
                "max_coverage_limit": max_coverage_limit,
            },
        )

    ratio = asset_value / Decimal(max_coverage_limit)
    if ratio >= Decimal("0.75"):
        mult = Decimal("1.1500")
        rationale = "High exposure ratio (>=75% of tier limit) adds +15% exposure multiplier."
    elif ratio >= Decimal("0.40"):
        mult = Decimal("1.0500")
        rationale = "Moderate exposure ratio (40%-75% of tier limit) adds +5% exposure multiplier."
    else:
        mult = Decimal("1.0000")
        rationale = "Standard exposure ratio (<40% of tier limit); no surcharge."

    return RuleEvaluation(
        rule_name="ASSET_EXPOSURE_LIMIT",
        rule_version="1.0.0",
        outcome="ADJUSTED" if mult != Decimal("1.0000") else "PASSED",
        multiplier_applied=mult,
        premium_delta=Decimal("0.00"),
        rationale=rationale,
        input_snapshot={
            "asset_value": str(asset_value),
            "max_coverage_limit": max_coverage_limit,
            "utilization_ratio": str(round(ratio, 4)),
        },
    )
