import { Database, ShieldCheck, Zap } from "lucide-react";
import type { QuoteResponse } from "../types/insurance";

interface StepQuoteReviewProps {
  quote: QuoteResponse;
  onBack: () => void;
  onProceedToBind: () => void;
}

export function StepQuoteReview({ quote, onBack, onProceedToBind }: StepQuoteReviewProps) {
  return (
    <div className="card">
      <div className="card-header row-between">
        <div>
          <h2>Step 3: Quote &amp; Underwriting Breakdown</h2>
          <p className="muted">
            Quote ID: <code>{quote.id}</code>
          </p>
        </div>
        <span className={`badge ${quote.cache_hit ? "badge-green" : "badge-amber"}`}>
          <Zap size={12} />
          Rate Cache: {quote.cache_hit ? "REDIS HIT" : "DB MISS → CACHED"}
        </span>
      </div>

      <div className="premium-banner">
        <div>
          <span className="muted">Final Annual Premium</span>
          <div className="big-price">${Number(quote.final_annual_premium).toLocaleString()}</div>
          <span className="muted">
            ${Number(quote.monthly_premium).toLocaleString()}/mo · {quote.coverage_tier} Tier
          </span>
        </div>
        <div className="metrics-mini">
          <div>
            <span>Base Rate</span>
            <strong>${Number(quote.base_premium).toLocaleString()}</strong>
          </div>
          <div>
            <span>Risk Multiplier</span>
            <strong>{quote.total_multiplier}x</strong>
          </div>
          <div>
            <span>Deductible Adj.</span>
            <strong>
              {Number(quote.deductible_adjustment) >= 0 ? "+" : ""}$
              {Number(quote.deductible_adjustment).toLocaleString()}
            </strong>
          </div>
          <div>
            <span>Riders</span>
            <strong>+${Number(quote.riders_premium).toLocaleString()}</strong>
          </div>
        </div>
      </div>

      <div className="section">
        <div className="row-between">
          <span className="section-title">
            <Database size={14} /> PostgreSQL Underwriting Rule Audit Trail
          </span>
          <span className="muted">{quote.audit_logs.length} rules evaluated</span>
        </div>

        <div className="audit-list">
          {quote.audit_logs.map((log) => (
            <div key={log.id} className="audit-row">
              <div className="audit-top">
                <strong>{log.rule_name}</strong>
                <div className="audit-tags">
                  <span className={`pill pill-${log.outcome.toLowerCase()}`}>{log.outcome}</span>
                  <span className="pill">{log.multiplier_applied}x</span>
                </div>
              </div>
              <p className="audit-rationale">{log.rationale}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="actions between">
        <button className="btn ghost" onClick={onBack}>
          Modify Inputs
        </button>
        <button className="btn primary" onClick={onProceedToBind}>
          <ShieldCheck size={16} /> Proceed to Bind Policy
        </button>
      </div>
    </div>
  );
}
