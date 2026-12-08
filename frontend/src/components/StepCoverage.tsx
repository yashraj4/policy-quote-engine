import type { CoverageTier, ProductLine, QuoteCreatePayload } from "../types/insurance";

interface StepCoverageProps {
  form: QuoteCreatePayload;
  loading: boolean;
  onChange: (patch: Partial<QuoteCreatePayload>) => void;
  onBack: () => void;
  onSubmit: () => void;
}

const PRODUCT_LINES: { value: ProductLine; label: string; desc: string }[] = [
  { value: "AUTO", label: "Auto", desc: "Personal & commuter vehicle protection" },
  { value: "HOME", label: "Homeowners", desc: "Dwelling, personal property & liability" },
  { value: "COMMERCIAL", label: "Commercial", desc: "Business property & general liability" },
];

const TIERS: { value: CoverageTier; label: string; desc: string }[] = [
  { value: "BASIC", label: "Basic", desc: "Essential statutory & catastrophe coverage" },
  { value: "STANDARD", label: "Standard", desc: "Balanced protection for most policyholders" },
  { value: "PREMIER", label: "Premier", desc: "High-limit replacement cost & priority claims" },
];

const DEDUCTIBLES = [250, 500, 1000, 2500];

const RIDERS = [
  { code: "ROADSIDE_ASSISTANCE", label: "Roadside Assistance", price: "$48/yr" },
  { code: "RENTAL_REIMBURSEMENT", label: "Rental Reimbursement", price: "$72/yr" },
  { code: "FLOOD_ENDORSEMENT", label: "Flood Endorsement", price: "$240/yr" },
  { code: "CYBER_LIABILITY", label: "Cyber Liability", price: "$135/yr" },
  { code: "UMBRELLA_EXCESS", label: "Umbrella Excess", price: "$310/yr" },
];

export function StepCoverage({
  form,
  loading,
  onChange,
  onBack,
  onSubmit,
}: StepCoverageProps) {
  const toggleRider = (code: string) => {
    const exists = form.riders.includes(code);
    const next = exists ? form.riders.filter((r) => r !== code) : [...form.riders, code];
    onChange({ riders: next });
  };

  return (
    <div className="card">
      <div className="card-header">
        <h2>Step 2: Coverage Tier &amp; Deductible</h2>
        <p className="muted">
          Select product line, coverage tier, deductible, and optional policy endorsements.
        </p>
      </div>

      <div className="section">
        <span className="section-title">Product Line</span>
        <div className="option-cards">
          {PRODUCT_LINES.map((p) => (
            <button
              key={p.value}
              type="button"
              className={`option-card ${form.product_line === p.value ? "selected" : ""}`}
              onClick={() => onChange({ product_line: p.value })}
            >
              <strong>{p.label}</strong>
              <span>{p.desc}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="section">
        <span className="section-title">Coverage Tier</span>
        <div className="option-cards">
          {TIERS.map((t) => (
            <button
              key={t.value}
              type="button"
              className={`option-card ${form.coverage_tier === t.value ? "selected" : ""}`}
              onClick={() => onChange({ coverage_tier: t.value })}
            >
              <strong>{t.label}</strong>
              <span>{t.desc}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="form-grid">
        <label className="field">
          <span>Deductible</span>
          <select
            value={form.deductible}
            onChange={(e) => onChange({ deductible: Number(e.target.value) })}
          >
            {DEDUCTIBLES.map((d) => (
              <option key={d} value={d}>
                ${d.toLocaleString()}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Insured Asset Value (USD)</span>
          <input
            type="number"
            min={1500}
            max={10000000}
            step={1000}
            value={form.asset_value}
            onChange={(e) => onChange({ asset_value: Number(e.target.value) || 1500 })}
          />
        </label>
      </div>

      <div className="section">
        <span className="section-title">Optional Riders</span>
        <div className="rider-grid">
          {RIDERS.map((r) => {
            const active = form.riders.includes(r.code);
            return (
              <label key={r.code} className={`rider-chip ${active ? "selected" : ""}`}>
                <input
                  type="checkbox"
                  checked={active}
                  onChange={() => toggleRider(r.code)}
                />
                <span>{r.label}</span>
                <small>{r.price}</small>
              </label>
            );
          })}
        </div>
      </div>

      <div className="actions between">
        <button className="btn ghost" onClick={onBack} disabled={loading}>
          Back
        </button>
        <button className="btn primary" onClick={onSubmit} disabled={loading}>
          {loading ? "Evaluating Underwriting Rules..." : "Calculate Quote"}
        </button>
      </div>
    </div>
  );
}
