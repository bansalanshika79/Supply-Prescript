
import { useEffect, useState } from "react";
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
} from "./services/api";
import "./App.css";

const RISK_LEVELS = [
  { name: "Monitor", color: "#329765" },
  { name: "Review", color: "#91C9A5" },
  { name: "Intervention", color: "#E5AD50" },
  { name: "Critical", color: "#D66B6B" },
];

const formatINR = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value ?? 0);

const formatNumber = (value) =>
  new Intl.NumberFormat("en-IN").format(value ?? 0);

function MetricCard({ label, value, detail }) {
  return (
    <article className="metric-card">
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

function App() {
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
          <div className="nav-item active">
            <span className="nav-indicator" />
            Overview
          </div>
          <div className="nav-item">Shipments</div>
          <div className="nav-item">Prescriptions</div>
          <div className="nav-item">Decision History</div>
        </div>

        <div className="sidebar-footer">
          <span className="status-dot" />
          API connection configured
        </div>
      </aside>

      <section className="main-content">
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
              />
              <MetricCard
                label="Delayed shipments"
                value={formatNumber(shipments.delayed_shipments)}
                detail={`${shipments.actual_delay_rate_percentage}% actual delay rate`}
              />
              <MetricCard
                label="On-time shipments"
                value={formatNumber(shipments.on_time_shipments)}
                detail="Delivered without recorded delay"
              />
              <MetricCard
                label="Average delay"
                value={`${shipments.average_delay_days} days`}
                detail={`Average lead time: ${shipments.average_lead_time_days} days`}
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
              ) : riskData.length ? (
                <>
                  <div className="donut-wrap">
                    <ResponsiveContainer width="100%" height={230}>
                      <PieChart>
                        <Pie
                          data={riskData}
                          dataKey="value"
                          nameKey="name"
                          innerRadius={64}
                          outerRadius={88}
                          paddingAngle={3}
                        >
                          {riskData.map((entry) => (
                            <Cell key={entry.name} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip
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
                          style={{ background: item.color }}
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
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={deliveryData} barSize={48}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="name" axisLine={false} tickLine={false} />
                    <YAxis
                      axisLine={false}
                      tickLine={false}
                      tickFormatter={formatNumber}
                    />
                    <Tooltip
                      formatter={(value) => [
                        formatNumber(value),
                        "Shipments",
                      ]}
                    />
                    <Bar
                      dataKey="shipments"
                      fill="#329765"
                      radius={[7, 7, 0, 0]}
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
                />
                <MetricCard
                  label="Total estimated cost"
                  value={formatINR(decisions.total_estimated_cost_inr)}
                  detail="Based on configured scenario estimates"
                />
              </div>

              <div className="charts-grid decision-charts">
                <ChartCard
                  title="Decisions by selected action"
                  description="Recorded manager selections"
                >
                  {actionData.length ? (
                    <ResponsiveContainer width="100%" height={240}>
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
                          tick={{ fontSize: 11 }}
                        />
                        <Tooltip />
                        <Bar
                          dataKey="decisions"
                          fill="#329765"
                          radius={[0, 6, 6, 0]}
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
                  {decisionStatusData.length ? (
                    <ResponsiveContainer width="100%" height={240}>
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
                          fill="#83B995"
                          radius={[6, 6, 0, 0]}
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

        <footer className="app-footer">
          SupplyPrescript · Closed-Loop Prescriptive Analytics
        </footer>
      </section>
    </main>
  );
}

export default App;
