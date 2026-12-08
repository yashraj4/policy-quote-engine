import http from "k6/http";
import { check, sleep } from "k6";
import { Rate, Trend } from "k6/metrics";

const quoteLatency = new Trend("quote_create_duration_ms");
const bindLatency = new Trend("policy_bind_duration_ms");
const idempotentReplayRate = new Rate("idempotent_replay_rate");

export const options = {
  scenarios: {
    quote_and_bind: {
      executor: "ramping-vus",
      startVUs: 5,
      stages: [
        { duration: "15s", target: 30 },
        { duration: "30s", target: 50 },
        { duration: "10s", target: 0 },
      ],
    },
  },
  thresholds: {
    http_req_duration: ["p(95)<150"],
    http_req_failed: ["rate<0.01"],
    quote_create_duration_ms: ["p(95)<150"],
    policy_bind_duration_ms: ["p(95)<150"],
  },
};

const BASE_URL = __ENV.API_BASE_URL || "http://localhost:8000";
const STATES = ["CA", "NY", "TX", "FL", "WA"];
const TIERS = ["BASIC", "STANDARD", "PREMIER"];
const LINES = ["AUTO", "HOME", "COMMERCIAL"];

export default function () {
  const vuId = __VU;
  const iter = __ITER;
  const stateCode = STATES[iter % STATES.length];
  const tier = TIERS[iter % TIERS.length];
  const line = LINES[iter % LINES.length];

  const quotePayload = JSON.stringify({
    applicant_name: `Load Tester ${vuId}-${iter}`,
    applicant_email: `load.${vuId}.${iter}@example.com`,
    applicant_age: 28 + (iter % 35),
    state_code: stateCode,
    product_line: line,
    coverage_tier: tier,
    deductible: 1000,
    credit_tier: "GOOD",
    prior_claims_count: iter % 2,
    asset_value: 40000,
    riders: ["ROADSIDE_ASSISTANCE"],
  });

  const quoteRes = http.post(`${BASE_URL}/quotes`, quotePayload, {
    headers: { "Content-Type": "application/json" },
  });

  const quoteOk = check(quoteRes, {
    "quote created (201)": (r) => r.status === 201,
    "quote has id": (r) => r.json("id") !== undefined,
  });
  quoteLatency.add(quoteRes.timings.duration);

  if (!quoteOk) {
    sleep(0.2);
    return;
  }

  const quoteId = quoteRes.json("id");
  const idemKey = `k6-bind-${vuId}-${iter}`;
  const bindPayload = JSON.stringify({
    quote_id: quoteId,
    payment_plan: "ANNUAL",
  });

  // 1st bind
  const bindRes = http.post(`${BASE_URL}/policies/bind`, bindPayload, {
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idemKey,
    },
  });

  check(bindRes, {
    "policy bound (201)": (r) => r.status === 201,
    "has policy_number": (r) => r.json("policy_number") !== undefined,
  });
  bindLatency.add(bindRes.timings.duration);

  // Retry with identical Idempotency-Key to verify safe replay under load
  const replayRes = http.post(`${BASE_URL}/policies/bind`, bindPayload, {
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idemKey,
    },
  });

  const replayOk = check(replayRes, {
    "replay returns 200": (r) => r.status === 200,
    "replay header set": (r) => r.headers["X-Idempotent-Replay"] === "true",
  });
  idempotentReplayRate.add(replayOk);

  sleep(0.1);
}
