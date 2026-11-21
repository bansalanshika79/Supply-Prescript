
import { useCallback, useEffect, useState } from "react";
import {
  Search,
  RefreshCw,
  History,
  IndianRupee,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  Filter,
  Clock3,
  Database,
  ShieldCheck,
} from "lucide-react";
import { getDecisionHistory } from "../services/api";
import "./OperationalPages.css";

const PAGE_SIZE = 10;

const formatINR = (value) => {
  if (value === null || value === undefined || value === "") return "—";

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(value) || 0);
};

const formatDate = (value) => {
  if (!value) return "—";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? "—"
    : date.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
};

const formatProbability = (value) => {
  if (value === null || value === undefined || value === "") {
    return "—";
  }

  const probability = Number(value);

  if (!Number.isFinite(probability)) return "—";

  return `${(probability * 100).toFixed(2)}%`;
};

const getStatusClass = (value) => {
  return String(value || "unknown")
    .toLowerCase()
    .replace(/[^a-z0-9-]/g, "-");
};

export default function DecisionHistoryPage() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [search, setSearch] = useState("");
  const [action, setAction] = useState("");
  const [status, setStatus] = useState("");

  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const params = {
        page,
        page_size: PAGE_SIZE,
      };

      if (search.trim()) {
        params.shipment_id = search.trim();
      }

      if (action) {
        params.selected_action = action;
      }

      if (status) {
        params.decision_status = status;
      }

      const response = await getDecisionHistory(params);
      const result = response.data;

      const items = Array.isArray(result?.items)
        ? result.items
        : [];

      setRecords(items);
      setTotal(Number(result?.total) || 0);
      setTotalPages(Number(result?.total_pages) || 0);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to retrieve decision history. Please try again."
      );

      setRecords([]);
      setTotal(0);
      setTotalPages(0);
    } finally {
      setLoading(false);
    }
  }, [page, search, action, status]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleSearch = (value) => {
    setSearch(value);
    setPage(1);
  };

  const handleAction = (value) => {
    setAction(value);
    setPage(1);
  };

  const handleStatus = (value) => {
    setStatus(value);
    setPage(1);
  };

  const calculatedPages = Math.ceil(total / PAGE_SIZE);
  const pages = totalPages || calculatedPages;
  const currentTotalPages = Math.max(1, pages);

  return (
    <div className="operational-page">
      <header className="operational-header">
        <div>
          <p className="eyebrow">OPERATIONAL RECORDS</p>
          <h1>Decision History</h1>
          <p className="page-description">
            Review manager-approved operational decisions
            recorded in the SupplyPrescript database.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={loadHistory}
          disabled={loading}
        >
          <RefreshCw
            size={16}
            className={loading ? "spin" : ""}
          />
          Refresh records
        </button>
      </header>

      <section className="operation-metrics history-summary">
        <article className="operation-metric">
          <span>
            <Database size={14} /> TOTAL RECORDS
          </span>
          <strong>{total.toLocaleString("en-IN")}</strong>
          <small>Matching database records</small>
        </article>

        <article className="operation-metric">
          <span>
            <History size={14} /> RECORDS ON THIS PAGE
          </span>
          <strong>{records.length}</strong>
          <small>Currently displayed</small>
        </article>

        <article className="operation-metric">
          <span>
            <Clock3 size={14} /> CURRENT PAGE
          </span>
          <strong>
            {page} / {currentTotalPages}
          </strong>
          <small>History pagination</small>
        </article>
      </section>

      <section className="history-toolbar">
        <div className="search-field">
          <Search size={18} />

          <input
            type="text"
            value={search}
            onChange={(event) => handleSearch(event.target.value)}
            placeholder="Search by shipment ID..."
            aria-label="Search by shipment ID"
          />

          {search && (
            <button
              type="button"
              className="history-clear-button"
              onClick={() => handleSearch("")}
              aria-label="Clear search"
            >
              ×
            </button>
          )}
        </div>

        <div className="history-filter">
          <Filter size={16} />

          <select
            value={action}
            onChange={(event) => handleAction(event.target.value)}
            aria-label="Filter by selected action"
          >
            <option value="">All actions</option>
            <option value="Air Freight">Air Freight</option>
            <option value="Secondary Supplier">
              Secondary Supplier
            </option>
            <option value="Delay Final Product Launch">
              Delay Final Product Launch
            </option>
          </select>
        </div>

        <div className="history-filter">
          <ShieldCheck size={16} />

          <select
            value={status}
            onChange={(event) => handleStatus(event.target.value)}
            aria-label="Filter by decision status"
          >
            <option value="">All statuses</option>
            <option value="EXECUTED">Executed</option>
            <option value="PENDING">Pending</option>
            <option value="FAILED">Failed</option>
          </select>
        </div>
      </section>

      {error && (
        <div className="operation-alert error">
          <AlertCircle size={18} />
          <span>{error}</span>

          <button
            type="button"
            className="history-retry-button"
            onClick={loadHistory}
          >
            Retry
          </button>
        </div>
      )}

      <section className="history-table-card">
        <div className="operation-section-heading">
          <div>
            <h2>Recorded decisions</h2>
            <p>
              Decision records retrieved directly from PostgreSQL.
            </p>
          </div>

          <History size={22} />
        </div>

        {loading ? (
          <div className="operation-empty">
            <RefreshCw className="spin" size={26} />
            <p>Loading decision records...</p>
          </div>
        ) : records.length === 0 ? (
          <div className="operation-empty">
            <History size={32} />
            <h3>No matching decisions found</h3>
            <p>
              Try changing your search or filters. Recorded
              decisions will appear here after submission.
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
                  <th>Risk level</th>
                  <th>Status</th>
                  <th>Date recorded</th>
                </tr>
              </thead>

              <tbody>
                {records.map((record) => (
                  <tr key={record.decision_id}>
                    <td>
                      <strong>
                        {record.shipment_id || "—"}
                      </strong>
                    </td>

                    <td>{record.selected_action || "—"}</td>

                    <td>
                      <span className="table-cost">
                        <IndianRupee size={13} />
                        {formatINR(record.estimated_cost)}
                      </span>
                    </td>

                    <td>
                      {formatProbability(record.delay_probability)}
                    </td>

                    <td>
                      {formatProbability(
                        record.scenario_delay_probability
                      )}
                    </td>

                    <td>
                      <span
                        className={`decision-status ${getStatusClass(
                          record.risk_status
                        )}`}
                      >
                        {record.risk_status || "Unknown"}
                      </span>
                    </td>

                    <td>
                      <span
                        className={`decision-status ${getStatusClass(
                          record.status
                        )}`}
                      >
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
          Showing {records.length} of {total} records
        </span>

        <div>
          <button
            className="secondary-button"
            disabled={page <= 1 || loading}
            onClick={() => setPage((current) => current - 1)}
          >
            <ChevronLeft size={17} />
            Previous
          </button>

          <button
            className="secondary-button"
            disabled={
              page >= currentTotalPages || loading || total === 0
            }
            onClick={() => setPage((current) => current + 1)}
          >
            Next
            <ChevronRight size={17} />
          </button>
        </div>
      </div>
    </div>
  );
}
