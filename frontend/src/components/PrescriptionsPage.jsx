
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

const formatPercent = (value) => {
  const number = Number(value);
  return Number.isFinite(number)
    ? `${(number * 100).toFixed(2)}%`
    : "—";
};

const getCost = (item) =>
  item.estimated_cost ??
  item.cost ??
  item.total_cost ??
  item.shipping_cost ??
  0;

const getProbability = (item) =>
  item.scenario_delay_probability ??
  item.delay_probability ??
  item.predicted_delay_probability;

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
  const [message, setMessage] = useState("");

  const loadPrescriptions = async (id = shipmentId) => {
    if (!id.trim()) {
      setError("Please enter a valid shipment ID.");
      return;
    }

    setLoading(true);
    setError("");
    setMessage("");
    setData(null);
    setSelectedAction("");

    try {
      const response = await getShipmentPrescriptions(id.trim());
      const result = response.data;

      if (result.status !== "success") {
        throw new Error("Unable to generate prescriptions.");
      }

      setData(result);

      const recommended = result.prescription_summary?.recommended_action;
      if (recommended) setSelectedAction(recommended);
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
    if (!data?.shipment_id || !selectedAction) {
      setError("Select a feasible prescription first.");
      return;
    }

    setSubmitting(true);
    setError("");
    setMessage("");

    try {
      const response = await executeDecision(
        data.shipment_id,
        selectedAction
      );

      setMessage(
        response.data.replayed
          ? "This decision was already recorded. Existing record retrieved."
          : "Manager decision successfully recorded."
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Unable to submit the decision."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const prediction = data?.prediction || {};
  const recommendations = data?.recommendations || [];
  const summary = data?.prescription_summary || {};

  const probability =
    prediction.delay_probability ??
    prediction.predicted_probability;

  const riskStatus =
    prediction.risk_status ??
    prediction.risk_level ??
    "See prediction details";

  return (
    <div className="operational-page">
      <header className="operational-header">
        <div>
          <p className="eyebrow">DECISION INTELLIGENCE</p>
          <h1>Prescriptions Centre</h1>
          <p className="page-description">
            Evaluate optimized business actions before recording
            an operational decision.
          </p>
        </div>
        <div className="live-indicator">
          <span /> Optimizer connected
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
          />
        </div>
        <button
          className="gold-button"
          onClick={() => loadPrescriptions()}
          disabled={loading}
        >
          {loading ? (
            <RefreshCw className="spin" size={17} />
          ) : (
            <Search size={17} />
          )}
          Generate prescriptions
        </button>
      </section>

      {error && (
        <div className="operation-alert error">
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      {message && (
        <div className="operation-alert success">
          <CheckCircle2 size={18} />
          {message}
        </div>
      )}

      {loading && (
        <div className="operation-empty">
          <RefreshCw className="spin" size={26} />
          <h3>Analyzing shipment</h3>
          <p>Running prediction and prescription optimization...</p>
        </div>
      )}

      {!loading && !data && !error && (
        <div className="operation-empty">
          <ShieldCheck size={34} />
          <h3>Ready to analyze a shipment</h3>
          <p>
            Enter a shipment ID to retrieve its actual prediction
            and feasible optimizer recommendations.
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
              <strong>{summary.total_feasible_options ?? recommendations.length}</strong>
              <small>Optimizer output</small>
            </article>
          </section>

          <div className="operation-section-heading">
            <div>
              <h2>Optimized action alternatives</h2>
              <p>
                Compare feasible actions using optimizer-generated
                estimates.
              </p>
            </div>
            <span className="currency-label">
              <IndianRupee size={14} /> INR
            </span>
          </div>

          {recommendations.length === 0 ? (
            <div className="operation-alert warning">
              <AlertTriangle size={18} />
              No feasible prescriptions were returned for this shipment.
            </div>
          ) : (
            <div className="prescription-grid">
              {recommendations.map((item, index) => {
                const action = item.action || item.selected_action || `Option ${index + 1}`;
                const recommended =
                  item.is_recommended === true ||
                  action === summary.recommended_action;
                const selected = selectedAction === action;
                const scenarioProbability = getProbability(item);

                return (
                  <article
                    key={`${action}-${index}`}
                    className={`prescription-card ${
                      selected ? "selected" : ""
                    } ${recommended ? "recommended" : ""}`}
                  >
                    {recommended && (
                      <span className="recommended-tag">
                        <CheckCircle2 size={13} /> Recommended
                      </span>
                    )}

                    <div className="prescription-icon">
                      {getActionIcon(action)}
                    </div>

                    <h3>{action}</h3>

                    {item.description && (
                      <p className="prescription-description">
                        {item.description}
                      </p>
                    )}

                    <div className="prescription-cost">
                      <span>Estimated cost</span>
                      <strong>{formatINR(getCost(item))}</strong>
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
                        <span>Lead time</span>
                        <strong>
                          {item.lead_time_days == null
                            ? "—"
                            : `${item.lead_time_days} days`}
                        </strong>
                      </div>

                      {item.risk_reduction != null && (
                        <div>
                          <TrendingDown size={15} />
                          <span>Risk reduction</span>
                          <strong>
                            {Number(item.risk_reduction).toFixed(2)}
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
                    </div>

                    <button
                      className={
                        selected
                          ? "selection-button selected-button"
                          : "selection-button"
                      }
                      onClick={() => setSelectedAction(action)}
                    >
                      {selected ? (
                        <>
                          <CheckCircle2 size={16} /> Selected
                        </>
                      ) : (
                        "Select this action"
                      )}
                    </button>
                  </article>
                );
              })}
            </div>
          )}

          {recommendations.length > 0 && (
            <section className="decision-submit-panel">
              <div>
                <p className="eyebrow">MANAGER APPROVAL</p>
                <h2>Record operational decision</h2>
                <p>
                  Selected action: <strong>{selectedAction || "None"}</strong>
                </p>
                <small>
                  This records the manager's decision in the database.
                  It does not execute the physical shipment action.
                </small>
              </div>

              <button
                className="gold-button"
                onClick={submitDecision}
                disabled={!selectedAction || submitting}
              >
                {submitting ? "Recording..." : "Confirm decision"}
              </button>
            </section>
          )}
        </>
      )}
    </div>
  );
}
