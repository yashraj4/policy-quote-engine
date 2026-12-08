import http from "k6/http";
import { check, sleep } from "k6";
import { Rate, Trend } from "k6/metrics";

const cacheHitRate = new Rate("redis_cache_hit_rate");
const lookupLatency = new Trend("rate_lookup_duration_ms");

export const options = {
  stages: [
    { duration: "10s", target: 25 },
    { duration: "30s", target: 100 },
    { duration: "10s", target: 0 },
  ],
  thresholds: {
    http_req_duration: ["p(95)<50", "p(99)<100"],
    http_req_failed: ["rate<0.01"],
    redis_cache_hit_rate: ["rate>0.95"],
  },
};

const BASE_URL = __ENV.API_BASE_URL || "http://localhost:8000";
const PRODUCT_LINES = ["AUTO", "HOME", "COMMERCIAL"];
const STATES = ["CA", "NY", "TX", "FL", "WA"];
const TIERS = ["BASIC", "STANDARD", "PREMIER"];

export default function () {
  const productLine = PRODUCT_LINES[Math.floor(Math.random() * PRODUCT_LINES.length)];
  const stateCode = STATES[Math.floor(Math.random() * STATES.length)];
  const coverageTier = TIERS[Math.floor(Math.random() * TIERS.length)];

  const res = http.get(
    `${BASE_URL}/rates?product_line=${productLine}&state_code=${stateCode}&coverage_tier=${coverageTier}`
  );

  check(res, {
    "status is 200": (r) => r.status === 200,
    "has base_annual_rate": (r) => r.json("base_annual_rate") !== undefined,
  });

  cacheHitRate.add(res.headers["X-Cache"] === "HIT");
  lookupLatency.add(res.timings.duration);
  sleep(0.05);
}
