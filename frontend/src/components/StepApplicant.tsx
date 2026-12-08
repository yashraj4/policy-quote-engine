import type { CreditTier, QuoteCreatePayload } from "../types/insurance";

interface StepApplicantProps {
  form: QuoteCreatePayload;
  onChange: (patch: Partial<QuoteCreatePayload>) => void;
  onNext: () => void;
}

const STATES = [
  { code: "CA", name: "California" },
  { code: "NY", name: "New York" },
  { code: "TX", name: "Texas" },
  { code: "FL", name: "Florida" },
  { code: "WA", name: "Washington" },
];

const CREDIT_TIERS: { value: CreditTier; label: string; hint: string }[] = [
  { value: "EXCELLENT", label: "Excellent (760+)", hint: "0.88x rate" },
  { value: "GOOD", label: "Good (700–759)", hint: "1.00x rate" },
  { value: "FAIR", label: "Fair (640–699)", hint: "1.18x rate" },
  { value: "POOR", label: "Poor (<640)", hint: "1.42x rate" },
];

export function StepApplicant({ form, onChange, onNext }: StepApplicantProps) {
  const isValid =
    form.applicant_name.trim().length >= 2 &&
    form.applicant_email.includes("@") &&
    form.applicant_age >= 18 &&
    form.applicant_age <= 95;

  return (
    <div className="card">
      <div className="card-header">
        <h2>Step 1: Applicant &amp; Risk Profile</h2>
        <p className="muted">
          Enter applicant demographics and historical risk indicators for underwriting evaluation.
        </p>
      </div>

      <div className="form-grid">
        <label className="field">
          <span>Full Name</span>
          <input
            type="text"
            value={form.applicant_name}
            onChange={(e) => onChange({ applicant_name: e.target.value })}
            placeholder="Jordan Vance"
          />
        </label>

        <label className="field">
          <span>Email Address</span>
          <input
            type="email"
            value={form.applicant_email}
            onChange={(e) => onChange({ applicant_email: e.target.value })}
            placeholder="jordan.vance@example.com"
          />
        </label>

        <label className="field">
          <span>Applicant Age</span>
          <input
            type="number"
            min={18}
            max={95}
            value={form.applicant_age}
            onChange={(e) => onChange({ applicant_age: Number(e.target.value) || 18 })}
          />
        </label>

        <label className="field">
          <span>State / Jurisdiction</span>
          <select
            value={form.state_code}
            onChange={(e) => onChange({ state_code: e.target.value })}
          >
            {STATES.map((s) => (
              <option key={s.code} value={s.code}>
                {s.code} — {s.name}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Credit Tier</span>
          <select
            value={form.credit_tier}
            onChange={(e) => onChange({ credit_tier: e.target.value as CreditTier })}
          >
            {CREDIT_TIERS.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label} ({t.hint})
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Prior Claims (Last 5 Years)</span>
          <input
            type="number"
            min={0}
            max={20}
            value={form.prior_claims_count}
            onChange={(e) => onChange({ prior_claims_count: Math.max(0, Number(e.target.value) || 0) })}
          />
        </label>
      </div>

      <div className="actions end">
        <button className="btn primary" onClick={onNext} disabled={!isValid}>
          Continue to Coverage
        </button>
      </div>
    </div>
  );
}
