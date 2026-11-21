
import { useState } from "react";
import {
  Search,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  TrendingDown,
  Clock3,
  IndianRupee,
  ShieldCheck,
  Zap,
  Truck,
  Package,
  Activity,
  X,
} from "lucide-react";

import {
  getShipmentPrescriptions,
  executeDecision,
} from "../services/api";

import "./OperationalPages.css";

const formatINR = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value) || 0);

const formatNumber = (value, digits = 2) => {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(digits) : "—";
};

const formatPercent = (value) => {
  const number = Number(value);
  return Number.isFinite(number)
    ? `${(number * 100).toFixed(2)}%`
    : "—";
};

const getActionIcon = (action = "") => {
  const value = action.toLowerCase();

  if (value.includes("air")) return <Zap size={20} />;
  if (value.includes("supplier")) return <Truck size={20} />;

  return <ShieldCheck size={20} />;
};

export default function PrescriptionsPage() {
  const [shipmentId, setShipmentId] = useState("SH00001");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedAction, setSelectedAction] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [toast, setToast] = useState(null);

  const showToast = (type, message) => {
    setToast({ type, message });
  };

  const loadPrescriptions = async (id = shipmentId) => {
    const cleanId = id.trim();

    if (!cleanId) {
      setError("Please enter a valid shipment ID.");
      return;
    }

    setLoading(true);
    setError("");
    setToast(null);
    setData(null);
    setSelectedAction("");

    try {
      const response = await getShipmentPrescriptions(cleanId);
      const result = response.data;

      if (result.status !== "success") {
        throw new Error("Unable to generate prescriptions.");
      }

      setData(result);

      const recommendations = result.recommendations || [];
      const recommended = result.prescription_summary?.recommended_action;

      const recommendedOption = recommendations.find(
        (item) =>
          item.action === recommended && item.feasible !== false
      );

      const firstFeasible = recommendations.find(
        (item) => item.feasible !== false
      );

      setSelectedAction(
        recommendedOption?.action || firstFeasible?.action || ""
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Unable to load shipment prescriptions."
      );
    } finally {
      setLoading(false);
    }
  };

  const submitDecision = async () => {
    if (!data?.shipment_id || !selectedAction || submitting) {
      return;
    }

    setSubmitting(true);
    setError("");
    setToast(null);

    try {
      const idempotencyKey =
        globalThis.crypto?.randomUUID?.() ||
        `${data.shipment_id}-${Date.now()}`;

      const response = await executeDecision(
        data.shipment_id,
        selectedAction,
        idempotencyKey
      );

      const decisionId = response.data?.decision_id;

      showToast(
        "success",
        response.data?.replayed
          ? `This decision was already recorded. Decision ID: ${decisionId || "Available in Decision History"}`
          : `Decision successfully recorded! Decision ID: ${decisionId || "Available in Decision History"}`
      );
    } catch (err) {
      const detail =
        err.response?.data?.detail ||
        err.message ||
        "Unable to record the decision.";

      showToast("error", detail);
    } finally {
      setSubmitting(false);
    }
  };

  const prediction = data?.prediction || {};
  const recommendations = data?.recommendations || [];
  const summary = data?.prescription_summary || {};

  const probability = prediction.delay_probability;

  const riskStatus =
    prediction.risk_status || "Not available";

  const feasibleRecommendations = recommendations.filter(
    (item) => item.feasible !== false
  );

  return (
    <div className="operational-page">

      {toast && (
        <div
          className={`decision-toast ${toast.type}`}
          role="status"
          aria-live="polite"
        >
          <div className="toast-icon">
            {toast.type === "success" ? (
              <CheckCircle2 size={22} />
            ) : (
              <AlertTriangle size={22} />
            )}
          </div>

          <div className="toast-content">
            <strong>
              {toast.type === "success"
                ? "Decision recorded"
                : "Decision not recorded"}
            </strong>
            <p>{toast.message}</p>
          </div>

          <button
            className="toast-close"
            onClick={() => setToast(null)}
            aria-label="Close notification"
          >
            <X size={18} />
          </button>
        </div>
      )}

      <header className="operational-header">
        <div>
          <p className="eyebrow">DECISION INTELLIGENCE</p>
          <h1>Prescriptions Centre</h1>
          <p className="page-description">
            Compare optimized business actions and record the
            manager's operational decision.
          </p>
        </div>

        <div className="live-indicator">
          <span />
          Optimizer connected
        </div>
      </header>

      <section className="operation-search">
        <div className="search-field">
          <Search size={19} />

          <input
            value={shipmentId}
            onChange={(event) => setShipmentId(event.target.value)}
            onKeyDown={(event) =>
              event.key === "Enter" && loadPrescriptions()
            }
            placeholder="Enter shipment ID, e.g. SH00001"
            aria-label="Shipment ID"
          />
        </div>

        <button
          className="gold-button"
          onClick={() => loadPrescriptions()}
          disabled={loading || submitting}
        >
          {loading ? (
            <RefreshCw className="spin" size={17} />
          ) : (
            <Search size={17} />
          )}
          {loading ? "Analyzing..." : "Generate prescriptions"}
        </button>
      </section>

      {error && (
        <div className="operation-alert error" role="alert">
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      {loading && (
        <div className="operation-empty">
          <RefreshCw className="spin" size={26} />
          <h3>Analyzing shipment</h3>
          <p>
            Running prediction and prescription optimization...
          </p>
        </div>
      )}

      {!loading && !data && !error && (
        <div className="operation-empty">
          <ShieldCheck size={34} />
          <h3>Ready to analyze a shipment</h3>
          <p>
            Enter a shipment ID to retrieve its actual prediction
            and optimizer-generated recommendations.
          </p>
        </div>
      )}

      {data && (
        <>
          <section className="operation-metrics">
            <article className="operation-metric">
              <span>SHIPMENT ID</span>
              <strong>{data.shipment_id}</strong>
              <small>Selected shipment</small>
            </article>

            <article className="operation-metric">
              <span>PREDICTED DELAY PROBABILITY</span>
              <strong>
                {probability == null
                  ? "—"
                  : formatPercent(probability)}
              </strong>
              <small>Model prediction</small>
            </article>

            <article className="operation-metric">
              <span>RISK STATUS</span>
              <strong>{riskStatus}</strong>
              <small>Prediction assessment</small>
            </article>

            <article className="operation-metric">
              <span>FEASIBLE OPTIONS</span>
              <strong>
                {summary.total_feasible_options ??
                  feasibleRecommendations.length}
              </strong>
              <small>Optimizer output</small>
            </article>
          </section>

          <div className="operation-section-heading">
            <div>
              <h2>Optimized action alternatives</h2>
              <p>
                Compare estimated cost, resulting delay probability
                and operational impact.
              </p>
            </div>

            <span className="currency-label">
              <IndianRupee size={14} />
              INR
            </span>
          </div>

          {recommendations.length === 0 ? (
            <div className="operation-alert warning">
              <AlertTriangle size={18} />
              No prescriptions were returned for this shipment.
            </div>
          ) : (
            <div className="prescription-grid">
              {recommendations.map((item, index) => {
                const action =
                  item.action || `Option ${index + 1}`;

                const feasible = item.feasible !== false;

                const recommended =
                  item.is_recommended === true ||
                  action === summary.recommended_action;

                const selected = selectedAction === action;

                const scenarioProbability =
                  item.scenario_delay_probability;

                const cost = item.estimated_cost ?? 0;

                const leadTime =
                  item.resulting_lead_time;

                const inventory =
                  item.resulting_inventory;

                return (
                  <article
                    key={`${action}-${index}`}
                    className={`prescription-card ${
                      selected ? "selected" : ""
                    } ${recommended ? "recommended" : ""} ${
                      !feasible ? "infeasible" : ""
                    }`}
                  >
                    {recommended && (
                      <span className="recommended-tag">
                        <CheckCircle2 size={13} />
                        Recommended
                      </span>
                    )}

                    {!feasible && (
                      <span className="recommended-tag">
                        <AlertTriangle size={13} />
                        Infeasible
                      </span>
                    )}

                    <div className="prescription-icon">
                      {getActionIcon(action)}
                    </div>

                    <h3>{action}</h3>

                    <div className="prescription-cost">
                      <span>Estimated action cost</span>
                      <strong>{formatINR(cost)}</strong>
                    </div>

                    <div className="prescription-details">
                      <div>
                        <TrendingDown size={15} />
                        <span>Scenario delay probability</span>
                        <strong>
                          {scenarioProbability == null
                            ? "—"
                            : formatPercent(scenarioProbability)}
                        </strong>
                      </div>

                      <div>
                        <Clock3 size={15} />
                        <span>Resulting lead time</span>
                        <strong>
                          {leadTime == null
                            ? "—"
                            : `${formatNumber(leadTime)} days`}
                        </strong>
                      </div>

                      {inventory != null && (
                        <div>
                          <Package size={15} />
                          <span>Resulting inventory</span>
                          <strong>
                            {formatNumber(inventory, 0)}
                          </strong>
                        </div>
                      )}

                      {item.risk_reduction != null && (
                        <div>
                          <TrendingDown size={15} />
                          <span>Risk reduction</span>
                          <strong>
                            {formatNumber(item.risk_reduction)} pp
                          </strong>
                        </div>
                      )}

                      {item.expected_business_cost != null && (
                        <div>
                          <IndianRupee size={15} />
                          <span>Expected business cost</span>
                          <strong>
                            {formatINR(item.expected_business_cost)}
                          </strong>
                        </div>
                      )}

                      {item.supplier_capacity != null && (
                        <div>
                          <Activity size={15} />
                          <span>Supplier capacity</span>
                          <strong>
                            {formatNumber(item.supplier_capacity, 0)}
                          </strong>
                        </div>
                      )}
                    </div>

                    {item.constraint_status && (
                      <p className="prescription-description">
                        {item.constraint_status}
                      </p>
                    )}

                    <button
                      className={
                        selected
                          ? "selection-button selected-button"
                          : "selection-button"
                      }
                      onClick={() => {
                        setSelectedAction(action);
                        setError("");
                        setToast(null);
                      }}
                      disabled={!feasible || submitting}
                    >
                      {selected ? (
                        <>
                          <CheckCircle2 size={16} />
                          Selected
                        </>
                      ) : feasible ? (
                        "Select this action"
                      ) : (
                        "Not available"
                      )}
                    </button>
                  </article>
                );
              })}
            </div>
          )}

          {feasibleRecommendations.length > 0 && (
            <section className="decision-submit-panel">
              <div>
                <p className="eyebrow">MANAGER APPROVAL</p>
                <h2>Record operational decision</h2>

                <p>
                  Selected action:{" "}
                  <strong>{selectedAction || "None"}</strong>
                </p>

                <small>
                  This records the manager's decision in PostgreSQL.
                  It does not physically execute the shipment action.
                </small>
              </div>

              <button
                className="gold-button"
                onClick={submitDecision}
                disabled={!selectedAction || submitting}
              >
                {submitting ? (
                  <>
                    <RefreshCw className="spin" size={16} />
                    Recording...
                  </>
                ) : (
                  <>
                    <CheckCircle2 size={16} />
                    Confirm decision
                  </>
                )}
              </button>
            </section>
          )}
        </>
      )}
    </div>
  );
}
