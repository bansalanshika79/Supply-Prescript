import PrescriptionsPage from "./components/PrescriptionsPage";
import DecisionHistoryPage from "./components/DecisionHistoryPage";
import { useEffect, useState, useCallback } from "react";
import LoginPage from "./components/LoginPage";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";

import {
  getDashboardAnalytics,
  getShipments,
  getShipmentDetails,
  getCurrentUser,
  getAccessToken,
  clearSession,
} from "./services/api";

import "./App.css";

const RISK_LEVELS = [
  { name: "Monitor", color: "#A78BFA" },
  { name: "Review", color: "#D6B4FF" },
  { name: "Intervention", color: "#E8BD75" },
  { name: "Critical", color: "#E987A8" },
];

const PAGE_SIZE = 10;

const formatINR = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value ?? 0);

const formatNumber = (value) =>
  new Intl.NumberFormat("en-IN").format(value ?? 0);

function MetricCard({ label, value, detail, accent }) {
  return (
    <article className={`metric-card ${accent || ""}`}>
      <p className="metric-label">{label}</p>
      <h2 className="metric-value">{value}</h2>
      <p className="metric-detail">{detail}</p>
    </article>
  );
}

function ChartCard({ title, description, children }) {
  return (
    <article className="chart-card">
      <div className="chart-heading">
        <div>
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
      </div>
      {children}
    </article>
  );
}

function OverviewPage({ analytics, riskData, loading, error, riskError }) {
  const shipments = analytics?.shipments;
  const decisions = analytics?.decisions;

  const deliveryData = shipments
    ? [
        { name: "On time", shipments: shipments.on_time_shipments },
        { name: "Delayed", shipments: shipments.delayed_shipments },
      ]
    : [];

  const actionData = (decisions?.action_breakdown ?? []).map((item) => ({
    name: item.action,
    decisions: item.decision_count,
  }));

  const decisionStatusData = (decisions?.status_breakdown ?? []).map(
    (item) => ({
      name: item.status,
      decisions: item.decision_count,
    })
  );

  return (
    <>
      <header className="topbar">
        <div>
          <p className="eyebrow">SUPPLY CHAIN OPERATIONS</p>
          <h1>Overview</h1>
          <p className="page-description">
            Monitor shipment performance and review operational decisions.
          </p>
        </div>
        <div className="system-status">
          <span className="status-dot" />
          Live dashboard
        </div>
      </header>

      {error && <div className="message-panel error-panel">{error}</div>}

      <section className="section-block">
        <div className="section-heading">
          <div>
            <h2>Operational performance</h2>
            <p>Shipment metrics from the connected dataset</p>
          </div>
          {analytics?.status && (
            <span className="data-status">{analytics.status}</span>
          )}
        </div>

        {loading && !analytics && (
          <div className="message-panel">Loading live analytics...</div>
        )}

        {shipments && (
          <div className="metrics-grid">
            <MetricCard
              label="Total shipments"
              value={formatNumber(shipments.total_shipments)}
              detail="Shipments in the dataset"
              accent="accent-purple"
            />
            <MetricCard
              label="Delayed shipments"
              value={formatNumber(shipments.delayed_shipments)}
              detail={`${shipments.actual_delay_rate_percentage}% actual delay rate`}
              accent="accent-rose"
            />
            <MetricCard
              label="On-time shipments"
              value={formatNumber(shipments.on_time_shipments)}
              detail="Delivered without recorded delay"
              accent="accent-lilac"
            />
            <MetricCard
              label="Average delay"
              value={`${shipments.average_delay_days} days`}
              detail={`Average lead time: ${shipments.average_lead_time_days} days`}
              accent="accent-gold"
            />
          </div>
        )}
      </section>

      <section className="section-block">
        <div className="section-heading">
          <div>
            <h2>Shipment intelligence</h2>
            <p>Understand delivery performance and predicted risk exposure</p>
          </div>
        </div>

        <div className="charts-grid">
          <ChartCard
            title="Shipment risk distribution"
            description="Model-based risk categories across shipments"
          >
            {riskError ? (
              <p className="chart-message">{riskError}</p>
            ) : riskData.length > 0 ? (
              <>
                <div className="donut-wrap">
                  <ResponsiveContainer width="100%" height={245}>
                    <PieChart>
                      <Pie
                        data={riskData}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={68}
                        outerRadius={94}
                        paddingAngle={4}
                        stroke="#211635"
                        strokeWidth={3}
                      >
                        {riskData.map((entry) => (
                          <Cell key={entry.name} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          background: "#211635",
                          border: "1px solid #A78BFA",
                          borderRadius: "10px",
                          color: "#FFFFFF",
                        }}
                        formatter={(value) => [
                          formatNumber(value),
                          "Shipments",
                        ]}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>

                <div className="chart-legend">
                  {riskData.map((item) => (
                    <div className="legend-item" key={item.name}>
                      <span
                        className="legend-dot"
                        style={{
                          background: item.color,
                          color: item.color,
                        }}
                      />
                      <span>{item.name}</span>
                      <strong>{formatNumber(item.value)}</strong>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <p className="chart-message">Loading risk distribution...</p>
            )}
          </ChartCard>

          <ChartCard
            title="Delivery performance"
            description="Actual on-time and delayed shipment counts"
          >
            {shipments ? (
              <ResponsiveContainer width="100%" height={285}>
                <BarChart data={deliveryData} barSize={52}>
                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    stroke="rgba(183,145,255,0.13)"
                  />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} />
                  <YAxis
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={formatNumber}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "#211635",
                      border: "1px solid #A78BFA",
                      borderRadius: "10px",
                      color: "#FFFFFF",
                    }}
                    formatter={(value) => [
                      formatNumber(value),
                      "Shipments",
                    ]}
                  />
                  <Bar
                    dataKey="shipments"
                    radius={[9, 9, 0, 0]}
                    fill="#A78BFA"
                    activeBar={{ fill: "#D6B4FF" }}
                  />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="chart-message">Loading delivery performance...</p>
            )}
          </ChartCard>
        </div>
      </section>

      <section className="section-block">
        <div className="section-heading">
          <div>
            <h2>Decision activity</h2>
            <p>Manager decisions recorded in the operational database</p>
          </div>
        </div>

        {decisions && (
          <>
            <div className="metrics-grid decision-grid">
              <MetricCard
                label="Recorded decisions"
                value={formatNumber(decisions.total_decisions)}
                detail="Saved decision records"
                accent="accent-purple"
              />
              <MetricCard
                label="Total estimated cost"
                value={formatINR(decisions.total_estimated_cost_inr)}
                detail="Based on configured scenario estimates"
                accent="accent-gold"
              />
            </div>

            <div className="charts-grid decision-charts">
              <ChartCard
                title="Decisions by selected action"
                description="Recorded manager selections"
              >
                {actionData.length > 0 ? (
                  <ResponsiveContainer width="100%" height={250}>
                    <BarChart data={actionData} layout="vertical">
                      <CartesianGrid
                        strokeDasharray="3 3"
                        horizontal={false}
                      />
                      <XAxis type="number" allowDecimals={false} />
                      <YAxis
                        type="category"
                        dataKey="name"
                        width={155}
                        tick={{ fontSize: 10 }}
                      />
                      <Tooltip />
                      <Bar
                        dataKey="decisions"
                        fill="#D6B4FF"
                        radius={[0, 8, 8, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="chart-message">
                    No decisions have been recorded yet.
                  </p>
                )}
              </ChartCard>

              <ChartCard
                title="Decision record status"
                description="Status of saved decision records"
              >
                {decisionStatusData.length > 0 ? (
                  <ResponsiveContainer width="100%" height={250}>
                    <BarChart data={decisionStatusData}>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        vertical={false}
                      />
                      <XAxis dataKey="name" />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar
                        dataKey="decisions"
                        fill="#E8BD75"
                        radius={[8, 8, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="chart-message">
                    No decision status records are available.
                  </p>
                )}
              </ChartCard>
            </div>
          </>
        )}
      </section>
    </>
  );
}

function ShipmentDetails({ shipment, onClose }) {
  if (!shipment) return null;

  const fields = [
    ["Shipment ID", shipment.shipment_id],
    ["Order date", shipment.order_date],
    ["Supplier", shipment.supplier],
    ["Product", shipment.product],
    ["Region", shipment.region],
    ["Transport mode", shipment.transport_mode],
    ["Quantity", formatNumber(shipment.quantity)],
    ["Demand", formatNumber(shipment.demand)],
    ["Inventory", formatNumber(shipment.inventory)],
    ["Lead time", `${shipment.lead_time_days} days`],
    ["Shipping cost", formatINR(shipment.shipping_cost)],
    ["Weather risk", shipment.weather_risk],
    [
      "Supplier reliability",
      shipment.supplier_reliability == null
        ? "—"
        : `${(shipment.supplier_reliability * 100).toFixed(0)}%`,
    ],
    ["Supplier capacity", formatNumber(shipment.supplier_capacity)],
    ["Expected delivery", shipment.expected_delivery_date],
    ["Actual delivery", shipment.actual_delivery_date],
    ["Delay", `${shipment.delay_days} days`],
    ["Delivery status", shipment.is_delayed ? "Delayed" : "On time"],
  ];

  return (
    <div className="detail-backdrop" onMouseDown={onClose}>
      <section
        className="shipment-detail-panel"
        role="dialog"
        aria-modal="true"
        aria-label="Shipment details"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="detail-header">
          <div>
            <p className="eyebrow">SHIPMENT RECORD</p>
            <h2>{shipment.shipment_id}</h2>
            <p>Individual shipment information</p>
          </div>
          <button
            type="button"
            className="detail-close"
            onClick={onClose}
            aria-label="Close details"
          >
            ×
          </button>
        </div>

        <div className="detail-grid">
          {fields.map(([label, value]) => (
            <div className="detail-field" key={label}>
              <span>{label}</span>
              <strong>{value ?? "—"}</strong>
            </div>
          ))}
        </div>

        <p className="detail-note">
          Shipment details are retrieved from the connected API.
        </p>
      </section>
    </div>
  );
}

function ShipmentsPage() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [riskStatus, setRiskStatus] = useState("");
  const [delayedOnly, setDelayedOnly] = useState(false);
  const [searchId, setSearchId] = useState("");
  const [searchError, setSearchError] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedShipment, setSelectedShipment] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const loadShipments = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const params = {
        skip: page * PAGE_SIZE,
        limit: PAGE_SIZE,
      };

      if (riskStatus) params.risk_status = riskStatus;
      if (delayedOnly) params.delayed_only = true;

      const response = await getShipments(params);

      setItems(response.data.items ?? []);
      setTotal(response.data.total ?? 0);
    } catch (err) {
      setItems([]);
      setTotal(0);
      setError(
        err.response?.data?.detail ||
          "Unable to load shipment records."
      );
    } finally {
      setLoading(false);
    }
  }, [page, riskStatus, delayedOnly]);

  useEffect(() => {
    loadShipments();
  }, [loadShipments]);

  const openDetails = async (shipmentId) => {
    setDetailLoading(true);
    setSearchError("");

    try {
      const response = await getShipmentDetails(shipmentId);
      const data = response.data;
      const shipment =
        data.shipment ?? data.item ?? data;

      setSelectedShipment(shipment);
    } catch (err) {
      setSearchError(
        err.response?.data?.detail ||
          "Unable to retrieve this shipment."
      );
    } finally {
      setDetailLoading(false);
    }
  };

  const submitSearch = async (event) => {
    event.preventDefault();

    const id = searchId.trim().toUpperCase();

    if (!id) {
      setSearchError("Enter a shipment ID to search.");
      return;
    }

    await openDetails(id);
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const changeRisk = (value) => {
    setPage(0);
    setRiskStatus(value);
  };

  const changeDelayed = (checked) => {
    setPage(0);
    setDelayedOnly(checked);
  };

  return (
    <>
      <header className="topbar">
        <div>
          <p className="eyebrow">SUPPLY CHAIN OPERATIONS</p>
          <h1>Shipment Explorer</h1>
          <p className="page-description">
            Search, filter and inspect shipment records from your dataset.
          </p>
        </div>
        <div className="system-status">
          <span className="status-dot" />
          Live shipment data
        </div>
      </header>

      <section className="section-block">
        <div className="section-heading">
          <div>
            <h2>Shipment records</h2>
            <p>
              {formatNumber(total)} records match the selected filters
            </p>
          </div>
          <span className="data-status">API CONNECTED</span>
        </div>

        <div className="shipment-search-card">
          <form className="shipment-search-form" onSubmit={submitSearch}>
            <div className="search-input-wrap">
              <label htmlFor="shipment-search">Find a shipment</label>
              <input
                id="shipment-search"
                type="text"
                value={searchId}
                onChange={(event) => setSearchId(event.target.value)}
                placeholder="Enter shipment ID, e.g. SH00001"
              />
            </div>
            <button type="submit" disabled={detailLoading}>
              {detailLoading ? "Searching..." : "Search shipment"}
            </button>
          </form>

          {searchError && (
            <p className="inline-error">{searchError}</p>
          )}

          <div className="shipment-filter-row">
            <div className="filter-control">
              <label htmlFor="risk-filter">Risk category</label>
              <select
                id="risk-filter"
                value={riskStatus}
                onChange={(event) => changeRisk(event.target.value)}
              >
                <option value="">All risk categories</option>
                <option value="MONITOR">Monitor</option>
                <option value="REVIEW">Review</option>
                <option value="INTERVENTION">Intervention</option>
                <option value="CRITICAL">Critical</option>
              </select>
            </div>

            <label className="delayed-toggle">
              <input
                type="checkbox"
                checked={delayedOnly}
                onChange={(event) =>
                  changeDelayed(event.target.checked)
                }
              />
              <span>Delayed shipments only</span>
            </label>

            <button
              type="button"
              className="reset-filters"
              onClick={() => {
                setRiskStatus("");
                setDelayedOnly(false);
                setPage(0);
                setSearchId("");
                setSearchError("");
              }}
            >
              Reset filters
            </button>
          </div>
        </div>
      </section>

      <section className="section-block">
        <div className="shipment-table-card">
          <div className="table-topline">
            <div>
              <h2>Shipment directory</h2>
              <p>
                Showing {items.length ? page * PAGE_SIZE + 1 : 0}–
                {page * PAGE_SIZE + items.length} of {formatNumber(total)}
              </p>
            </div>
            <span className="table-page-label">
              Page {page + 1} of {totalPages}
            </span>
          </div>

          {error && (
            <div className="message-panel error-panel">{error}</div>
          )}

          <div className="shipment-table-scroll">
            <table className="shipment-table">
              <thead>
                <tr>
                  <th>Shipment ID</th>
                  <th>Supplier</th>
                  <th>Product</th>
                  <th>Region</th>
                  <th>Transport</th>
                  <th>Lead time</th>
                  <th>Delay</th>
                  <th>Shipping cost</th>
                  <th>Status</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan="10" className="table-empty">
                      Loading shipment records...
                    </td>
                  </tr>
                ) : items.length === 0 ? (
                  <tr>
                    <td colSpan="10" className="table-empty">
                      No shipments match these filters.
                    </td>
                  </tr>
                ) : (
                  items.map((shipment) => (
                    <tr key={shipment.shipment_id}>
                      <td className="shipment-id">
                        {shipment.shipment_id}
                      </td>
                      <td>{shipment.supplier}</td>
                      <td>{shipment.product}</td>
                      <td>{shipment.region}</td>
                      <td>{shipment.transport_mode}</td>
                      <td>{shipment.lead_time_days} days</td>
                      <td>{shipment.delay_days} days</td>
                      <td>{formatINR(shipment.shipping_cost)}</td>
                      <td>
                        <span
                          className={`delivery-badge ${
                            shipment.is_delayed
                              ? "delivery-delayed"
                              : "delivery-ontime"
                          }`}
                        >
                          {shipment.is_delayed ? "Delayed" : "On time"}
                        </span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="view-details-button"
                          onClick={() =>
                            openDetails(shipment.shipment_id)
                          }
                        >
                          View
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="pagination-row">
            <button
              type="button"
              disabled={page === 0 || loading}
              onClick={() => setPage((current) => current - 1)}
            >
              Previous
            </button>

            <span>
              Page {page + 1} / {totalPages}
            </span>

            <button
              type="button"
              disabled={page + 1 >= totalPages || loading}
              onClick={() => setPage((current) => current + 1)}
            >
              Next
            </button>
          </div>
        </div>
      </section>

      {selectedShipment && (
        <ShipmentDetails
          shipment={selectedShipment}
          onClose={() => setSelectedShipment(null)}
        />
      )}
    </>
  );
}

function DashboardApp({ user, onLogout }) {
  const [activePage, setActivePage] = useState("overview");
  const [analytics, setAnalytics] = useState(null);
  const [riskData, setRiskData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [riskError, setRiskError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      setLoading(true);
      setError("");
      setRiskError("");

      try {
        const response = await getDashboardAnalytics();
        if (active) setAnalytics(response.data);
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "Unable to load dashboard analytics."
          );
        }
      }

      try {
        const riskResponses = await Promise.all(
          RISK_LEVELS.map((risk) =>
            getShipments({
              risk_status: risk.name.toUpperCase(),
              limit: 1,
              skip: 0,
            })
          )
        );

        if (active) {
          setRiskData(
            riskResponses.map((response, index) => ({
              name: RISK_LEVELS[index].name,
              value: response.data.total ?? 0,
              color: RISK_LEVELS[index].color,
            }))
          );
        }
      } catch {
        if (active) {
          setRiskError("Risk distribution is currently unavailable.");
        }
      }

      if (active) setLoading(false);
    }

    loadDashboard();

    return () => {
      active = false;
    };
  }, []);

  const navigate = (page) => setActivePage(page);

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">S</div>
          <div>
            <h1>SupplyPrescript</h1>
            <span>Decision Intelligence</span>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-heading">WORKSPACE</p>

          <button
            type="button"
            className={`nav-item ${
              activePage === "overview" ? "active" : ""
            }`}
            onClick={() => navigate("overview")}
          >
            <span className="nav-indicator" />
            Overview
          </button>

          <button
            type="button"
            className={`nav-item ${
              activePage === "shipments" ? "active" : ""
            }`}
            onClick={() => navigate("shipments")}
          >
            <span className="nav-indicator" />
            Shipments
          </button>

          <button
            type="button"
            className="nav-item"
            onClick={() => navigate("prescriptions")}
          >
            <span className="nav-indicator" />
            Prescriptions
          </button>

          <button
            type="button"
            className="nav-item"
            onClick={() => navigate("history")}
          >
            <span className="nav-indicator" />
            Decision History
          </button>
        </div>

<div className="sidebar-footer">
  <details className="sidebar-account-menu">
    <summary
      className="sidebar-user-profile"
      aria-label="Open account menu"
    >
      <span className="sidebar-user-avatar">
        {(user?.username || "U").charAt(0).toUpperCase()}
      </span>

      <span className="sidebar-user-details">
        <strong>{user?.username || "User"}</strong>
        <span>{user?.role || "USER"}</span>
      </span>

      <span className="sidebar-account-chevron" aria-hidden="true">
        ⌃
      </span>
    </summary>

    <div className="sidebar-account-popover">
      <div className="sidebar-connection-status">
        <span className="status-dot" />
        <span>API connection configured</span>
      </div>

      <button
        type="button"
        className="sidebar-logout-button"
        onClick={onLogout}
      >
        <span>Log out</span>
      </button>
    </div>
  </details>
</div>

      </aside>

      <section className="main-content">
        {activePage === "overview" && (
          <OverviewPage
            analytics={analytics}
            riskData={riskData}
            loading={loading}
            error={error}
            riskError={riskError}
          />
        )}

        {activePage === "shipments" && <ShipmentsPage />}

        {activePage === "prescriptions" && <PrescriptionsPage />}

        {activePage === "history" && <DecisionHistoryPage />}

        <footer className="app-footer">
          SupplyPrescript · Closed-Loop Prescriptive Analytics
        </footer>
      </section>
    </main>
  );
}

function App() {
  const [user, setUser] = useState(null);
  const [checkingSession, setCheckingSession] = useState(true);

  useEffect(() => {
    let active = true;

    const validateSession = async () => {
      if (!getAccessToken()) {
        if (active) setCheckingSession(false);
        return;
      }

      try {
        const response = await getCurrentUser();

        if (active) {
          setUser(response.data);
        }
      } catch {
        clearSession();

        if (active) {
          setUser(null);
        }
      } finally {
        if (active) {
          setCheckingSession(false);
        }
      }
    };

    validateSession();

    const handleUnauthorized = () => {
      clearSession();
      setUser(null);
    };

    window.addEventListener(
      "auth:unauthorized",
      handleUnauthorized
    );

    return () => {
      active = false;
      window.removeEventListener(
        "auth:unauthorized",
        handleUnauthorized
      );
    };
  }, []);

  const handleLogin = async () => {
    try {
      const response = await getCurrentUser();
      setUser(response.data);
    } catch {
      clearSession();
      setUser(null);
    }
  };

  const handleLogout = () => {
    clearSession();
    setUser(null);
  };

  if (checkingSession) {
    return (
      <div className="login-page">
        <div className="login-card">
          <p>Verifying your secure session...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <LoginPage onLogin={handleLogin} />;
  }

  return (
    <DashboardApp
      user={user}
      onLogout={handleLogout}
    />
  );
}

export default App;
