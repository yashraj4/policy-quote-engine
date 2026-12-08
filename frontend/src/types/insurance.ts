export type ProductLine = "AUTO" | "HOME" | "COMMERCIAL";
export type CoverageTier = "BASIC" | "STANDARD" | "PREMIER";
export type CreditTier = "EXCELLENT" | "GOOD" | "FAIR" | "POOR";

export interface QuoteCreatePayload {
  applicant_name: string;
  applicant_email: string;
  applicant_age: number;
  state_code: string;
  product_line: ProductLine;
  coverage_tier: CoverageTier;
  deductible: number;
  credit_tier: CreditTier;
  prior_claims_count: number;
  asset_value: number;
  riders: string[];
}

export interface AuditLogEntry {
  id: number;
  rule_name: string;
  rule_version: string;
  outcome: "PASSED" | "ADJUSTED" | "DECLINED";
  multiplier_applied: string;
  premium_delta: string;
  rationale: string;
  input_snapshot: Record<string, unknown>;
  evaluated_at: string;
}

export interface QuoteResponse {
  id: string;
  applicant_name: string;
  applicant_email: string;
  applicant_age: number;
  state_code: string;
  product_line: ProductLine;
  coverage_tier: CoverageTier;
  deductible: number;
  credit_tier: CreditTier;
  prior_claims_count: number;
  asset_value: string;
  riders: string[];
  base_premium: string;
  total_multiplier: string;
  deductible_adjustment: string;
  riders_premium: string;
  final_annual_premium: string;
  monthly_premium: string;
  status: string;
  expires_at: string;
  created_at: string;
  cache_hit: boolean;
  audit_logs: AuditLogEntry[];
}

export interface PolicyBindPayload {
  quote_id: string;
  payment_plan: "ANNUAL" | "MONTHLY";
}

export interface PolicyResponse {
  id: string;
  policy_number: string;
  quote_id: string;
  status: string;
  effective_date: string;
  expiration_date: string;
  bound_at: string;
  final_annual_premium: string;
  monthly_premium: string;
  coverage_tier: CoverageTier;
  product_line: ProductLine;
  applicant_name: string;
  idempotent_replay: boolean;
}

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details?: unknown;
    request_id?: string;
  };
}
