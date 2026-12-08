from typing import Any


class AppError(Exception):
    """Base application error rendered into a structured JSON error envelope."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class RateNotFoundError(AppError):
    def __init__(self, product_line: str, state_code: str, coverage_tier: str) -> None:
        super().__init__(
            code="RATE_NOT_FOUND",
            message=f"No active base rate found for {product_line}/{state_code}/{coverage_tier}.",
            status_code=404,
            details={
                "product_line": product_line,
                "state_code": state_code,
                "coverage_tier": coverage_tier,
            },
        )


class QuoteNotFoundError(AppError):
    def __init__(self, quote_id: str) -> None:
        super().__init__(
            code="QUOTE_NOT_FOUND",
            message=f"Quote '{quote_id}' was not found.",
            status_code=404,
            details={"quote_id": quote_id},
        )


class QuoteExpiredError(AppError):
    def __init__(self, quote_id: str, expired_at: str) -> None:
        super().__init__(
            code="QUOTE_EXPIRED",
            message=f"Quote '{quote_id}' expired at {expired_at} and cannot be bound.",
            status_code=409,
            details={"quote_id": quote_id, "expired_at": expired_at},
        )


class UnderwritingDeclinedError(AppError):
    def __init__(self, reason: str, details: Any = None) -> None:
        super().__init__(
            code="UNDERWRITING_DECLINED",
            message=reason,
            status_code=422,
            details=details,
        )


class PolicyAlreadyBoundError(AppError):
    def __init__(self, quote_id: str, policy_number: str) -> None:
        super().__init__(
            code="POLICY_ALREADY_BOUND",
            message=f"Quote '{quote_id}' is already bound to policy '{policy_number}'.",
            status_code=409,
            details={"quote_id": quote_id, "policy_number": policy_number},
        )


class IdempotencyConflictError(AppError):
    def __init__(self, idempotency_key: str) -> None:
        super().__init__(
            code="IDEMPOTENCY_CONFLICT",
            message=(
                f"Idempotency-Key '{idempotency_key}' was already used with a different request payload."
            ),
            status_code=409,
            details={"idempotency_key": idempotency_key},
        )


class MissingIdempotencyKeyError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="MISSING_IDEMPOTENCY_KEY",
            message="The 'Idempotency-Key' header is required for policy binding.",
            status_code=400,
        )
