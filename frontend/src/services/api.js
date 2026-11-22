
import axios from "axios";

const TOKEN_KEY = "supplyprescript_access_token";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

// Attach the active session token to protected API requests.
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(TOKEN_KEY);

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

// Clear an expired or invalid session.
// Do not clear the session for an incorrect login attempt.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const requestUrl = error.config?.url || "";

    if (
      error.response?.status === 401 &&
      !requestUrl.includes("/api/v1/auth/login")
    ) {
      sessionStorage.removeItem(TOKEN_KEY);
      window.dispatchEvent(new Event("auth:unauthorized"));
    }

    return Promise.reject(error);
  }
);

// Authentication
export const loginUser = async (credentials) => {
  const response = await api.post("/api/v1/auth/login", credentials);

  sessionStorage.setItem(
    TOKEN_KEY,
    response.data.access_token
  );

  return response;
};

export const getCurrentUser = () =>
  api.get("/api/v1/auth/me");

export const getAccessToken = () =>
  sessionStorage.getItem(TOKEN_KEY);

export const clearSession = () =>
  sessionStorage.removeItem(TOKEN_KEY);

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
  idempotencyKey
) =>
  api.post("/api/v1/decisions/execute", {
    shipment_id: shipmentId,
    selected_action: selectedAction,
    idempotency_key: idempotencyKey,
  });

// Decision history
export const getDecisionHistory = (params = {}) =>
  api.get("/api/v1/decisions/history", { params });

export default api;
