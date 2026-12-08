import { CheckCircle2, KeyRound, RefreshCw } from "lucide-react";
import type { PolicyResponse, QuoteResponse } from "../types/insurance";

interface StepPolicyBindProps {
  quote: QuoteResponse;
  idempotencyKey: string;
  paymentPlan: "ANNUAL" | "MONTHLY";
  boundPolicy: PolicyResponse | null;
  loading: boolean;
  onPaymentPlanChange: (plan: "ANNUAL" | "MONTHLY") => void;
  onRegenerateKey: () => void;
  onBind: () => void;
  onStartNew: () => void;
}

export function StepPolicyBind({
  quote,
  idempotencyKey,
  paymentPlan,
  boundPolicy,
  loading,
  onPaymentPlanChange,
  onRegenerateKey,
  onBind,
  onStartNew,
}: StepPolicyBindProps) {
  return (
    <div className="card">
      <div className="card-header">
        <h2>Step 4: Policy Binding &amp; Idempotency</h2>
        <p className="muted">
          Bind quote <code>{quote.id}</code> using an <code>Idempotency-Key</code> header to
          prevent duplicate policy issuance on network retries.
        </p>
      </div>

      {!boundPolicy ? (
        <>
          <div className="form-grid">
            <div className="field">
              <span>Idempotency-Key Header</span>
              <div className="key-box">
                <code>{idempotencyKey}</code>
                <button
                  type="button"
                  className="icon-btn"
                  onClick={onRegenerateKey}
                  title="Generate new key"
                >
                  <RefreshCw size={14} />
                </button>
              </div>
            </div>

            <label className="field">
              <span>Payment Plan</span>
              <select
                value={paymentPlan}
                onChange={(e) => onPaymentPlanChange(e.target.value as "ANNUAL" | "MONTHLY")}
              >
                <option value="ANNUAL">
                  Annual (${Number(quote.final_annual_premium).toLocaleString()}/yr)
                </option>
                <option value="MONTHLY">
                  Monthly (${Number(quote.monthly_premium).toLocaleString()}/mo)
                </option>
              </select>
            </label>
          </div>

          <div className="actions between">
            <button className="btn ghost" onClick={onStartNew} disabled={loading}>
              Start New Quote
            </button>
            <button className="btn primary" onClick={onBind} disabled={loading}>
              <KeyRound size={16} /> {loading ? "Binding Policy..." : "Bind Policy Now"}
            </button>
          </div>
        </>
      ) : (
        <div className="policy-success">
          <div className="success-header">
            <CheckCircle2 size={28} />
            <div>
              <h3>Policy Bound Successfully</h3>
              <p className="muted">
                Policy Number: <strong>{boundPolicy.policy_number}</strong>
              </p>
            </div>
            {boundPolicy.idempotent_replay && (
              <span className="badge badge-green">Idempotent Replay (X-Idempotent-Replay)</span>
            )}
          </div>

          <div className="metrics-mini policy-grid">
            <div>
              <span>Insured</span>
              <strong>{boundPolicy.applicant_name}</strong>
            </div>
            <div>
              <span>Line / Tier</span>
              <strong>
                {boundPolicy.product_line} · {boundPolicy.coverage_tier}
              </strong>
            </div>
            <div>
              <span>Annual Premium</span>
              <strong>${Number(boundPolicy.final_annual_premium).toLocaleString()}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>{boundPolicy.status}</strong>
            </div>
          </div>

          <div className="actions between">
            <button className="btn ghost" onClick={onBind} disabled={loading}>
              <RefreshCw size={14} /> Replay Bind Request (Same Key)
            </button>
            <button className="btn primary" onClick={onStartNew}>
              Create Another Quote
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
