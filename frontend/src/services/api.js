
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

export const getDashboardAnalytics = () =>
  api.get("/api/v1/dashboard/analytics");

export const getShipments = (params = {}) =>
  api.get("/api/v1/shipments/", { params });

export const getShipmentDetails = (shipmentId) =>
  api.get(`/api/v1/shipments/${encodeURIComponent(shipmentId)}`);

export const getShipmentPrediction = (shipmentId) =>
  api.get(
    `/api/v1/predictions/shipments/${encodeURIComponent(shipmentId)}`
  );

export const getShipmentPrescriptions = (shipmentId) =>
  api.get(
    `/api/v1/prescriptions/shipments/${encodeURIComponent(shipmentId)}`
  );

export const executeDecision = (
  shipmentId,
  selectedAction,
  idempotencyKey = crypto.randomUUID()
) =>
  api.post("/api/v1/decisions/execute", {
    shipment_id: shipmentId,
    selected_action: selectedAction,
    idempotency_key: idempotencyKey,
  });

export const getDecisionHistory = (params = {}) =>
  api.get("/api/v1/decisions/history", { params });

export default api;
