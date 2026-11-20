
import axios from "axios";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

// Dashboard
export const getDashboardAnalytics = () =>
  api.get("/api/v1/dashboard/analytics");

// Shipments
export const getShipments = (params = {}) =>
  api.get("/api/v1/shipments/", { params });

export const getShipmentDetails = (shipmentId) =>
  api.get(
    `/api/v1/shipments/${encodeURIComponent(shipmentId)}`
  );

// Predictions
export const getShipmentPrediction = (shipmentId) =>
  api.get(
    `/api/v1/predictions/shipments/${encodeURIComponent(shipmentId)}`
  );

// Prescriptions
export const getShipmentPrescriptions = (shipmentId) =>
  api.get(
    `/api/v1/prescriptions/shipments/${encodeURIComponent(shipmentId)}`
  );

// Generate an idempotency key once per decision submission.
// Reuse the same key if retrying the same submission.
export const createIdempotencyKey = () => {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }

  return `decision-${Date.now()}-${Math.random()
    .toString(36)
    .slice(2, 14)}`;
};

// Execute a manager's selected decision
export const executeDecision = (
  shipmentId,
  selectedAction,
  idempotencyKey = createIdempotencyKey()
) => {
  if (!shipmentId || !selectedAction) {
    throw new Error("Shipment ID and selected action are required.");
  }

  if (
    typeof idempotencyKey !== "string" ||
    idempotencyKey.length < 16 ||
    idempotencyKey.length > 100
  ) {
    throw new Error("A valid idempotency key is required.");
  }

  return api.post("/api/v1/decisions/execute", {
    shipment_id: shipmentId,
    selected_action: selectedAction,
    idempotency_key: idempotencyKey,
  });
};

// Decision history
export const getDecisionHistory = (params = {}) =>
  api.get("/api/v1/decisions/history", { params });

export default api;
