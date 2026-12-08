import pytest


@pytest.mark.asyncio
async def test_create_and_fetch_quote(client):
    payload = {
        "applicant_name": "Alex Mercer",
        "applicant_email": "alex@example.com",
        "applicant_age": 31,
        "state_code": "WA",
        "product_line": "AUTO",
        "coverage_tier": "PREMIER",
        "deductible": 500,
        "credit_tier": "EXCELLENT",
        "prior_claims_count": 0,
        "asset_value": 55000,
        "riders": ["ROADSIDE_ASSISTANCE", "RENTAL_REIMBURSEMENT"],
    }
    resp = await client.post("/quotes", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "QUOTED"
    assert len(data["audit_logs"]) >= 6

    fetch = await client.get(f"/quotes/{data['id']}")
    assert fetch.status_code == 200
    assert fetch.json()["id"] == data["id"]


@pytest.mark.asyncio
async def test_schema_validation_error_envelope(client):
    payload = {
        "applicant_name": "A",
        "applicant_email": "not-an-email",
        "applicant_age": 15,
        "state_code": "ZZ",
        "product_line": "AUTO",
        "coverage_tier": "BASIC",
        "deductible": 300,
        "credit_tier": "GOOD",
        "prior_claims_count": 0,
        "asset_value": 20000,
    }
    resp = await client.post("/quotes", json=payload)
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "SCHEMA_VALIDATION_ERROR"
    assert "request_id" in body["error"]
