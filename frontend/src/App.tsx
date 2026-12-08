import { useCallback, useEffect, useState } from "react";
import { AlertCircle, Shield } from "lucide-react";
import {
  ApiClientError,
  bindPolicy,
  createQuote,
  fetchHealth,
  fetchPolicies,
  fetchQuotes,
} from "./api/client";
import { PolicyExplorer } from "./components/PolicyExplorer";
import { StepApplicant } from "./components/StepApplicant";
import { StepCoverage } from "./components/StepCoverage";
import { StepIndicator } from "./components/StepIndicator";
import { StepPolicyBind } from "./components/StepPolicyBind";
import { StepQuoteReview } from "./components/StepQuoteReview";
import type { PolicyResponse, QuoteCreatePayload, QuoteResponse } from "./types/insurance";

const INITIAL_FORM: QuoteCreatePayload = {
  applicant_name: "Jordan Vance",
  applicant_email: "jordan.vance@example.com",
  applicant_age: 34,
  state_code: "CA",
  product_line: "AUTO",
  coverage_tier: "STANDARD",
  deductible: 500,
  credit_tier: "EXCELLENT",
  prior_claims_count: 0,
  asset_value: 45000,
  riders: ["ROADSIDE_ASSISTANCE"],
};

function generateIdempotencyKey(): string {
  return `idem-${crypto.randomUUID()}`;
}

export function App() {
  const [tab, setTab] = useState<"wizard" | "explorer">("wizard");
  const [step, setStep] = useState<number>(1);
  const [form, setForm] = useState<QuoteCreatePayload>(INITIAL_FORM);
  const [quote, setQuote] = useState<QuoteResponse | null>(null);
  const [boundPolicy, setBoundPolicy] = useState<PolicyResponse | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState<string>(generateIdempotencyKey);
  const [paymentPlan, setPaymentPlan] = useState<"ANNUAL" | "MONTHLY">("ANNUAL");
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<{ code: string; message: string; requestId?: string } | null>(
    null
  );
  const [health, setHealth] = useState<{ status: string; database: string; redis: string } | null>(
    null
  );
  const [quotesList, setQuotesList] = useState<QuoteResponse[]>([]);
  const [policiesList, setPoliciesList] = useState<PolicyResponse[]>([]);

  const loadLedger = useCallback(async () => {
    try {
      const [q, p] = await Promise.all([fetchQuotes(), fetchPolicies()]);
      setQuotesList(q);
      setPoliciesList(p);
    } catch {
      // Backend might not be running during static preview
    }
  }, []);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: "offline", database: "unknown", redis: "unknown" }));
    loadLedger();
  }, [loadLedger]);

  const updateForm = (patch: Partial<QuoteCreatePayload>) => {
    setForm((prev) => ({ ...prev, ...patch }));
  };

  const handleCalculateQuote = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await createQuote(form);
      setQuote(result);
      setBoundPolicy(null);
      setIdempotencyKey(generateIdempotencyKey());
      setStep(3);
      loadLedger();
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError({ code: err.code, message: err.message, requestId: err.requestId });
      } else {
        setError({ code: "NETWORK_ERROR", message: "Unable to reach FastAPI backend." });
      }
    } finally {
      setLoading(false);
    }
  };

  const handleBindPolicy = async () => {
    if (!quote) return;
    setLoading(true);
    setError(null);
    try {
      const result = await bindPolicy(
        { quote_id: quote.id, payment_plan: paymentPlan },
        idempotencyKey
      );
      setBoundPolicy(result);
      loadLedger();
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError({ code: err.code, message: err.message, requestId: err.requestId });
      } else {
        setError({ code: "NETWORK_ERROR", message: "Unable to bind policy." });
      }
    } finally {
      setLoading(false);
    }
  };

  const handleStartNew = () => {
    setStep(1);
    setQuote(null);
    setBoundPolicy(null);
    setError(null);
    setIdempotencyKey(generateIdempotencyKey());
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Shield size={20} />
          </div>
          <div>
            <h1>Policy Quote &amp; Underwriting Engine</h1>
            <p className="muted">FastAPI · PostgreSQL Audit Trails · Redis Rate Cache · k6</p>
          </div>
        </div>

        <div className="topbar-right">
          {health && (
            <div className="health-pills">
              <span className={`badge ${health.database === "ok" ? "badge-green" : "badge-amber"}`}>
                PG: {health.database}
              </span>
              <span className={`badge ${health.redis === "ok" ? "badge-green" : "badge-amber"}`}>
                Redis: {health.redis}
              </span>
            </div>
          )}
          <div className="tab-group">
            <button
              className={`tab-btn ${tab === "wizard" ? "active" : ""}`}
              onClick={() => setTab("wizard")}
            >
              Quote Wizard
            </button>
            <button
              className={`tab-btn ${tab === "explorer" ? "active" : ""}`}
              onClick={() => {
                setTab("explorer");
                loadLedger();
              }}
            >
              Quotes &amp; Policies
            </button>
          </div>
        </div>
      </header>

      <main className="container">
        {error && (
          <div className="error-banner" role="alert">
            <AlertCircle size={18} />
            <div>
              <strong>{error.code}:</strong> {error.message}
              {error.requestId && (
                <span className="muted"> (request_id: {error.requestId})</span>
              )}
            </div>
          </div>
        )}

        {tab === "wizard" ? (
          <>
            <StepIndicator
              currentStep={step}
              steps={["Applicant Risk", "Coverage & Riders", "Underwriting Audit", "Bind Policy"]}
            />

            {step === 1 && (
              <StepApplicant form={form} onChange={updateForm} onNext={() => setStep(2)} />
            )}
            {step === 2 && (
              <StepCoverage
                form={form}
                loading={loading}
                onChange={updateForm}
                onBack={() => setStep(1)}
                onSubmit={handleCalculateQuote}
              />
            )}
            {step === 3 && quote && (
              <StepQuoteReview
                quote={quote}
                onBack={() => setStep(2)}
                onProceedToBind={() => setStep(4)}
              />
            )}
            {step === 4 && quote && (
              <StepPolicyBind
                quote={quote}
                idempotencyKey={idempotencyKey}
                paymentPlan={paymentPlan}
                boundPolicy={boundPolicy}
                loading={loading}
                onPaymentPlanChange={setPaymentPlan}
                onRegenerateKey={() => setIdempotencyKey(generateIdempotencyKey())}
                onBind={handleBindPolicy}
                onStartNew={handleStartNew}
              />
            )}
          </>
        ) : (
          <PolicyExplorer
            quotes={quotesList}
            policies={policiesList}
            onRefresh={loadLedger}
            onSelectQuote={(selected) => {
              setQuote(selected);
              setBoundPolicy(null);
              setStep(3);
              setTab("wizard");
            }}
          />
        )}
      </main>
    </div>
  );
}

export default App;
