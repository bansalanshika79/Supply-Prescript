
import { useCallback, useEffect, useState } from "react";
import {
  Search,
  RefreshCw,
  History,
  IndianRupee,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
} from "lucide-react";
import { getDecisionHistory } from "../services/api";
import "./OperationalPages.css";

const formatINR = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value) || 0);

const formatDate = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString("en-IN");
};

const extractRecords = (data) => {
  if (Array.isArray(data)) return data;

  return (
    data?.decisions ||
    data?.items ||
    data?.results ||
    data?.records ||
    data?.data ||
    []
  );
};

export default function DecisionHistoryPage() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [action, setAction] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize] = useState(10);
  const [total, setTotal] = useState(0);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const params = {
        page,
        page_size: pageSize,
      };

      if (search.trim()) params.shipment_id = search.trim();
      if (action) params.selected_action = action;
      if (status) params.decision_status = status;

      const response = await getDecisionHistory(params);
      const result = response.data;
      const items = extractRecords(result);

      setRecords(items);
      setTotal(
        result?.total ??
        result?.total_records ??
        result?.total_count ??
        items.length
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to retrieve decision history."
      );
      setRecords([]);
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, search, action, status]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="operational-page">
      <header className="operational-header">
        <div>
          <p className="eyebrow">OPERATIONAL RECORDS</p>
          <h1>Decision History</h1>
          <p className="page-description">
            Review manager-approved operational decisions recorded
            in the SupplyPrescript database.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={loadHistory}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh records
        </button>
      </header>

      <section className="operation-metrics history-summary">
        <article className="operation-metric">
          <span>TOTAL RECORDS</span>
          <strong>{total}</strong>
          <small>Matching database records</small>
        </article>

        <article className="operation-metric">
          <span>RECORDS ON THIS PAGE</span>
          <strong>{records.length}</strong>
          <small>Current page</small>
        </article>

        <article className="operation-metric">
          <span>CURRENT PAGE</span>
          <strong>{page} / {totalPages}</strong>
          <small>Pagination</small>
        </article>
      </section>

      <section className="history-toolbar">
        <div className="search-field">
          <Search size={18} />
          <input
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(1);
            }}
            placeholder="Search by shipment ID"
          />
        </div>

        <select
          value={action}
          onChange={(event) => {
            setAction(event.target.value);
            setPage(1);
          }}
        >
          <option value="">All actions</option>
          <option value="Air Freight">Air Freight</option>
          <option value="Secondary Supplier">Secondary Supplier</option>
          <option value="Delay Final Product Launch">
            Delay Final Product Launch
          </option>
        </select>

        <select
          value={status}
          onChange={(event) => {
            setStatus(event.target.value);
            setPage(1);
          }}
        >
          <option value="">All statuses</option>
          <option value="EXECUTED">Executed</option>
          <option value="PENDING">Pending</option>
          <option value="FAILED">Failed</option>
        </select>
      </section>

      {error && (
        <div className="operation-alert error">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      <section className="history-table-card">
        <div className="operation-section-heading">
          <div>
            <h2>Recorded decisions</h2>
            <p>Decision records retrieved from PostgreSQL.</p>
          </div>
          <History size={22} />
        </div>

        {loading ? (
          <div className="operation-empty">
            <RefreshCw className="spin" size={24} />
            <p>Loading decision records...</p>
          </div>
        ) : records.length === 0 ? (
          <div className="operation-empty">
            <History size={30} />
            <h3>No matching decisions found</h3>
            <p>
              Recorded decisions will appear here after a manager
              submits a prescription.
            </p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="operational-table">
              <thead>
                <tr>
                  <th>Shipment ID</th>
                  <th>Selected action</th>
                  <th>Estimated cost</th>
                  <th>Baseline risk</th>
                  <th>Scenario risk</th>
                  <th>Status</th>
                  <th>Date recorded</th>
                </tr>
              </thead>

              <tbody>
                {records.map((record, index) => (
                  <tr key={record.decision_id || record.id || index}>
                    <td>
                      <strong>{record.shipment_id || "—"}</strong>
                    </td>
                    <td>{record.selected_action || "—"}</td>
                    <td>
                      <span className="table-cost">
                        <IndianRupee size={13} />
                        {formatINR(record.estimated_cost)}
                      </span>
                    </td>
                    <td>
                      {record.baseline_delay_probability == null
                        ? "—"
                        : `${(Number(record.baseline_delay_probability) * 100).toFixed(2)}%`}
                    </td>
                    <td>
                      {record.scenario_delay_probability == null
                        ? "—"
                        : `${(Number(record.scenario_delay_probability) * 100).toFixed(2)}%`}
                    </td>
                    <td>
                      <span className={`decision-status ${String(record.status || "unknown").toLowerCase()}`}>
                        {record.status || "Unknown"}
                      </span>
                    </td>
                    <td>{formatDate(record.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="history-pagination">
        <span>
          Page {page} of {totalPages}
        </span>

        <div>
          <button
            className="secondary-button"
            disabled={page <= 1 || loading}
            onClick={() => setPage((current) => current - 1)}
          >
            <ChevronLeft size={17} /> Previous
          </button>

          <button
            className="secondary-button"
            disabled={page >= totalPages || loading}
            onClick={() => setPage((current) => current + 1)}
          >
            Next <ChevronRight size={17} />
          </button>
        </div>
      </div>
    </div>
  );
}
