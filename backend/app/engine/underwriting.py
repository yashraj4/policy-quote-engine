from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.engine.rules import (
    DEDUCTIBLE_FACTORS,
    RIDER_ANNUAL_COSTS,
    RuleEvaluation,
    evaluate_age_rule,
    evaluate_asset_exposure_rule,
    evaluate_claims_rule,
    evaluate_credit_rule,
    evaluate_eligibility_rule,
)
from app.errors import UnderwritingDeclinedError
from app.schemas import QuoteCreateRequest

TWO_PLACES = Decimal("0.01")
FOUR_PLACES = Decimal("0.0001")


@dataclass(frozen=True)
class UnderwritingResult:
    base_premium: Decimal
    total_multiplier: Decimal
    deductible_adjustment: Decimal
    riders_premium: Decimal
    final_annual_premium: Decimal
    monthly_premium: Decimal
    audit_trail: list[RuleEvaluation]


def _money(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def run_underwriting_engine(
    request: QuoteCreateRequest,
    rate_row: dict[str, Any],
) -> UnderwritingResult:
    """
    Execute deterministic underwriting rules for a quote request against a base rate row.
    Raises UnderwritingDeclinedError if any hard-stop eligibility or exposure rule fails.
    """
    audit_trail: list[RuleEvaluation] = []

    min_deductible = int(rate_row["min_deductible"])
    if request.deductible < min_deductible:
        raise UnderwritingDeclinedError(
            f"Requested deductible (${request.deductible}) is below minimum (${min_deductible}) "
            f"for {request.product_line.value}/{request.state_code}.",
            details={"min_deductible": min_deductible, "requested": request.deductible},
        )

    # 1. Eligibility gate
    eligibility = evaluate_eligibility_rule(
        prior_claims_count=request.prior_claims_count,
        credit_tier=request.credit_tier.value,
        applicant_age=request.applicant_age,
    )
    audit_trail.append(eligibility)
    if eligibility.outcome == "DECLINED":
        raise UnderwritingDeclinedError(
            eligibility.rationale,
            details={"rule": eligibility.rule_name, "snapshot": eligibility.input_snapshot},
        )

    # 2. Asset exposure limit check
    exposure = evaluate_asset_exposure_rule(
        asset_value=request.asset_value,
        max_coverage_limit=int(rate_row["max_coverage_limit"]),
    )
    audit_trail.append(exposure)
    if exposure.outcome == "DECLINED":
        raise UnderwritingDeclinedError(
            exposure.rationale,
            details={"rule": exposure.rule_name, "snapshot": exposure.input_snapshot},
        )

    base_premium = Decimal(str(rate_row["base_annual_rate"]))
    regional_mult = Decimal(str(rate_row["regional_hazard_multiplier"]))

    # 3. Regional hazard factor
    audit_trail.append(
        RuleEvaluation(
            rule_name="REGIONAL_HAZARD_FACTOR",
            rule_version="1.0.0",
            outcome="ADJUSTED" if regional_mult != Decimal("1.0000") else "PASSED",
            multiplier_applied=regional_mult,
            premium_delta=Decimal("0.00"),
            rationale=f"State '{request.state_code}' regional hazard multiplier {regional_mult}x.",
            input_snapshot={
                "state_code": request.state_code,
                "product_line": request.product_line.value,
            },
        )
    )

    # 4. Age, claims, credit rules
    age_eval = evaluate_age_rule(request.applicant_age, request.product_line.value)
    claims_eval = evaluate_claims_rule(request.prior_claims_count)
    credit_eval = evaluate_credit_rule(request.credit_tier.value)
    audit_trail.extend([age_eval, claims_eval, credit_eval])

    total_multiplier = (
        regional_mult
        * exposure.multiplier_applied
        * age_eval.multiplier_applied
        * claims_eval.multiplier_applied
        * credit_eval.multiplier_applied
    ).quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)

    risk_adjusted_premium = _money(base_premium * total_multiplier)

    # 5. Deductible factor
    deductible_factor = DEDUCTIBLE_FACTORS[request.deductible]
    after_deductible = _money(risk_adjusted_premium * deductible_factor)
    deductible_adjustment = _money(after_deductible - risk_adjusted_premium)
    audit_trail.append(
        RuleEvaluation(
            rule_name="DEDUCTIBLE_ADJUSTMENT",
            rule_version="1.0.0",
            outcome="ADJUSTED" if deductible_factor != Decimal("1.0000") else "PASSED",
            multiplier_applied=deductible_factor,
            premium_delta=deductible_adjustment,
            rationale=(
                f"Deductible ${request.deductible} applies {deductible_factor}x factor "
                f"({'+' if deductible_adjustment >= 0 else ''}${deductible_adjustment})."
            ),
            input_snapshot={"deductible": request.deductible},
        )
    )

    # 6. Optional riders
    riders_premium = Decimal("0.00")
    for rider in request.riders:
        cost = RIDER_ANNUAL_COSTS[rider]
        riders_premium += cost
        audit_trail.append(
            RuleEvaluation(
                rule_name=f"RIDER_{rider}",
                rule_version="1.0.0",
                outcome="ADJUSTED",
                multiplier_applied=Decimal("1.0000"),
                premium_delta=cost,
                rationale=f"Added optional rider '{rider}' (+${cost}/yr).",
                input_snapshot={"rider": rider},
            )
        )

    final_annual_premium = _money(after_deductible + riders_premium)
    monthly_premium = _money(final_annual_premium / Decimal("12"))

    return UnderwritingResult(
        base_premium=_money(base_premium),
        total_multiplier=total_multiplier,
        deductible_adjustment=deductible_adjustment,
        riders_premium=_money(riders_premium),
        final_annual_premium=final_annual_premium,
        monthly_premium=monthly_premium,
        audit_trail=audit_trail,
    )
