import type { PolicyResponse, QuoteResponse } from "../types/insurance";

interface PolicyExplorerProps {
  quotes: QuoteResponse[];
  policies: PolicyResponse[];
  onRefresh: () => void;
  onSelectQuote: (quote: QuoteResponse) => void;
}

export function PolicyExplorer({
  quotes,
  policies,
  onRefresh,
  onSelectQuote,
}: PolicyExplorerProps) {
  return (
    <div className="explorer-grid">
      <div className="card">
        <div className="card-header row-between">
          <div>
            <h3>Recent Quotes ({quotes.length})</h3>
            <p className="muted">Click any quote to inspect its PostgreSQL audit trail.</p>
          </div>
          <button className="btn ghost" onClick={onRefresh}>
            Refresh
          </button>
        </div>

        {quotes.length === 0 ? (
          <p className="muted">No quotes generated yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Applicant</th>
                  <th>Line / Tier</th>
                  <th>State</th>
                  <th>Annual</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {quotes.map((q) => (
                  <tr key={q.id} onClick={() => onSelectQuote(q)} className="clickable">
                    <td>{q.applicant_name}</td>
                    <td>
                      {q.product_line} / {q.coverage_tier}
                    </td>
                    <td>{q.state_code}</td>
                    <td>${Number(q.final_annual_premium).toLocaleString()}</td>
                    <td>
                      <span className={`pill pill-${q.status.toLowerCase()}`}>{q.status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-header">
          <h3>Bound Policies ({policies.length})</h3>
          <p className="muted">Policies issued via idempotent /policies/bind.</p>
        </div>

        {policies.length === 0 ? (
          <p className="muted">No policies bound yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Policy #</th>
                  <th>Applicant</th>
                  <th>Tier</th>
                  <th>Annual</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {policies.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <code>{p.policy_number}</code>
                    </td>
                    <td>{p.applicant_name}</td>
                    <td>{p.coverage_tier}</td>
                    <td>${Number(p.final_annual_premium).toLocaleString()}</td>
                    <td>
                      <span className="pill pill-bound">{p.status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
