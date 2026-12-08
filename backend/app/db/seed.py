from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import RateTable

SEED_RATES = [
    # AUTO
    ("AUTO", "CA", "BASIC", Decimal("980.00"), Decimal("1.1800"), 250, 100000),
    ("AUTO", "CA", "STANDARD", Decimal("1350.00"), Decimal("1.1800"), 250, 300000),
    ("AUTO", "CA", "PREMIER", Decimal("1890.00"), Decimal("1.1800"), 250, 1000000),
    ("AUTO", "NY", "BASIC", Decimal("1040.00"), Decimal("1.2200"), 250, 100000),
    ("AUTO", "NY", "STANDARD", Decimal("1420.00"), Decimal("1.2200"), 250, 300000),
    ("AUTO", "NY", "PREMIER", Decimal("1980.00"), Decimal("1.2200"), 250, 1000000),
    ("AUTO", "TX", "BASIC", Decimal("860.00"), Decimal("1.1000"), 250, 100000),
    ("AUTO", "TX", "STANDARD", Decimal("1190.00"), Decimal("1.1000"), 250, 300000),
    ("AUTO", "TX", "PREMIER", Decimal("1650.00"), Decimal("1.1000"), 250, 1000000),
    ("AUTO", "FL", "BASIC", Decimal("1120.00"), Decimal("1.2500"), 500, 100000),
    ("AUTO", "FL", "STANDARD", Decimal("1540.00"), Decimal("1.2500"), 500, 300000),
    ("AUTO", "FL", "PREMIER", Decimal("2120.00"), Decimal("1.2500"), 500, 1000000),
    ("AUTO", "WA", "BASIC", Decimal("820.00"), Decimal("1.0400"), 250, 100000),
    ("AUTO", "WA", "STANDARD", Decimal("1120.00"), Decimal("1.0400"), 250, 300000),
    ("AUTO", "WA", "PREMIER", Decimal("1580.00"), Decimal("1.0400"), 250, 1000000),
    # HOME
    ("HOME", "CA", "BASIC", Decimal("1250.00"), Decimal("1.2400"), 500, 350000),
    ("HOME", "CA", "STANDARD", Decimal("1780.00"), Decimal("1.2400"), 500, 750000),
    ("HOME", "CA", "PREMIER", Decimal("2540.00"), Decimal("1.2400"), 500, 2000000),
    ("HOME", "NY", "BASIC", Decimal("1180.00"), Decimal("1.1400"), 500, 350000),
    ("HOME", "NY", "STANDARD", Decimal("1690.00"), Decimal("1.1400"), 500, 750000),
    ("HOME", "NY", "PREMIER", Decimal("2390.00"), Decimal("1.1400"), 500, 2000000),
    ("HOME", "TX", "BASIC", Decimal("1340.00"), Decimal("1.2100"), 500, 350000),
    ("HOME", "TX", "STANDARD", Decimal("1890.00"), Decimal("1.2100"), 500, 750000),
    ("HOME", "TX", "PREMIER", Decimal("2680.00"), Decimal("1.2100"), 500, 2000000),
    ("HOME", "FL", "BASIC", Decimal("1580.00"), Decimal("1.3500"), 1000, 350000),
    ("HOME", "FL", "STANDARD", Decimal("2240.00"), Decimal("1.3500"), 1000, 750000),
    ("HOME", "FL", "PREMIER", Decimal("3190.00"), Decimal("1.3500"), 1000, 2000000),
    ("HOME", "WA", "BASIC", Decimal("960.00"), Decimal("1.0500"), 500, 350000),
    ("HOME", "WA", "STANDARD", Decimal("1380.00"), Decimal("1.0500"), 500, 750000),
    ("HOME", "WA", "PREMIER", Decimal("1960.00"), Decimal("1.0500"), 500, 2000000),
    # COMMERCIAL
    ("COMMERCIAL", "CA", "BASIC", Decimal("2200.00"), Decimal("1.1900"), 1000, 1000000),
    ("COMMERCIAL", "CA", "STANDARD", Decimal("3150.00"), Decimal("1.1900"), 1000, 2500000),
    ("COMMERCIAL", "CA", "PREMIER", Decimal("4600.00"), Decimal("1.1900"), 1000, 5000000),
    ("COMMERCIAL", "NY", "BASIC", Decimal("2350.00"), Decimal("1.2200"), 1000, 1000000),
    ("COMMERCIAL", "NY", "STANDARD", Decimal("3380.00"), Decimal("1.2200"), 1000, 2500000),
    ("COMMERCIAL", "NY", "PREMIER", Decimal("4890.00"), Decimal("1.2200"), 1000, 5000000),
    ("COMMERCIAL", "TX", "BASIC", Decimal("1950.00"), Decimal("1.1200"), 1000, 1000000),
    ("COMMERCIAL", "TX", "STANDARD", Decimal("2790.00"), Decimal("1.1200"), 1000, 2500000),
    ("COMMERCIAL", "TX", "PREMIER", Decimal("4120.00"), Decimal("1.1200"), 1000, 5000000),
    ("COMMERCIAL", "FL", "BASIC", Decimal("2450.00"), Decimal("1.2800"), 1000, 1000000),
    ("COMMERCIAL", "FL", "STANDARD", Decimal("3520.00"), Decimal("1.2800"), 1000, 2500000),
    ("COMMERCIAL", "FL", "PREMIER", Decimal("5150.00"), Decimal("1.2800"), 1000, 5000000),
    ("COMMERCIAL", "WA", "BASIC", Decimal("1820.00"), Decimal("1.0600"), 1000, 1000000),
    ("COMMERCIAL", "WA", "STANDARD", Decimal("2610.00"), Decimal("1.0600"), 1000, 2500000),
    ("COMMERCIAL", "WA", "PREMIER", Decimal("3840.00"), Decimal("1.0600"), 1000, 5000000),
]


async def seed_rate_tables(session: AsyncSession) -> int:
    """Idempotently seed base rate tables if empty or missing entries."""
    existing = await session.execute(select(RateTable.product_line, RateTable.state_code, RateTable.coverage_tier))
    existing_keys = {(row[0], row[1], row[2]) for row in existing.all()}

    inserted = 0
    for product_line, state_code, coverage_tier, base_rate, hazard_mult, min_ded, max_cov in SEED_RATES:
        if (product_line, state_code, coverage_tier) not in existing_keys:
            session.add(
                RateTable(
                    product_line=product_line,
                    state_code=state_code,
                    coverage_tier=coverage_tier,
                    base_annual_rate=base_rate,
                    regional_hazard_multiplier=hazard_mult,
                    min_deductible=min_ded,
                    max_coverage_limit=max_cov,
                    is_active=True,
                )
            )
            inserted += 1

    if inserted > 0:
        await session.commit()
    return inserted
