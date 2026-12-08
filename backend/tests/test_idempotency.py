import pytest


@pytest.mark.asyncio
async def test_bind_policy_idempotency_and_conflict(client):
    quote_resp = await client.post(
        "/quotes",
        json={
            "applicant_name": "Taylor Reed",
            "applicant_email": "taylor@example.com",
            "applicant_age": 38,
            "state_code": "TX",
            "product_line": "HOME",
            "coverage_tier": "STANDARD",
            "deductible": 1000,
            "credit_tier": "GOOD",
            "prior_claims_count": 0,
            "asset_value": 350000,
            "riders": ["FLOOD_ENDORSEMENT"],
        },
    )
    assert quote_resp.status_code == 201
    quote_id = quote_resp.json()["id"]

    # Missing Idempotency-Key -> 400
    missing = await client.post("/policies/bind", json={"quote_id": quote_id})
    assert missing.status_code == 400
    assert missing.json()["error"]["code"] == "MISSING_IDEMPOTENCY_KEY"

    # First bind -> 201
    bind_1 = await client.post(
        "/policies/bind",
        json={"quote_id": quote_id, "payment_plan": "ANNUAL"},
        headers={"Idempotency-Key": "bind-key-001"},
    )
    assert bind_1.status_code == 201
    policy_1 = bind_1.json()
    assert policy_1["idempotent_replay"] is False
    assert policy_1["policy_number"].startswith("POL-HOM-")

    # Exact retry with same key -> 200 replay
    bind_2 = await client.post(
        "/policies/bind",
        json={"quote_id": quote_id, "payment_plan": "ANNUAL"},
        headers={"Idempotency-Key": "bind-key-001"},
    )
    assert bind_2.status_code == 200
    assert bind_2.headers.get("X-Idempotent-Replay") == "true"
    policy_2 = bind_2.json()
    assert policy_2["id"] == policy_1["id"]
    assert policy_2["idempotent_replay"] is True

    # Reuse same key with different payload -> 409 IDEMPOTENCY_CONFLICT
    conflict = await client.post(
        "/policies/bind",
        json={"quote_id": quote_id, "payment_plan": "MONTHLY"},
        headers={"Idempotency-Key": "bind-key-001"},
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
