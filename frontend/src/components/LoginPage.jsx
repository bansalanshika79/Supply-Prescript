
import { useState } from "react";
import { loginUser } from "../services/api";
import {
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  ShieldCheck,
  Activity,
  Boxes,
} from "lucide-react";
import "./LoginPage.css";

function LoginPage({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (!username.trim() || !password) {
      setError("Please enter your username and password.");
      return;
    }

    setLoading(true);

    try {
      await loginUser({
        username: username.trim(),
        password,
      });

      onLogin();
    } catch (err) {
      const status = err.response?.status;

      if (status === 401) {
        setError("Invalid username or password.");
      } else if (status === 503) {
        setError("Authentication service is temporarily unavailable.");
      } else if (!err.response) {
        setError("Unable to connect to the server. Please try again.");
      } else {
        setError(
          err.response?.data?.detail ||
          "Login failed. Please try again."
        );
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="login-page">
      <section className="login-layout">
        <div className="login-intro">
          <div className="login-brand">
            <div className="login-brand-icon">
              <Activity size={25} />
            </div>
            <span>SUPPLYPRESCRIPT</span>
          </div>

          <div className="login-intro-content">
            <span className="login-eyebrow">
              INTELLIGENCE FOR BETTER DECISIONS
            </span>

            <h1>
              From supply chain
              <br />
              uncertainty to
              <br />
              <span>decisive action.</span>
            </h1>

            <p>
              Predict shipment delays, evaluate operational
              alternatives, and make informed decisions through
              a connected prescriptive analytics platform.
            </p>

            <div className="login-feature-list">
              <div className="login-feature">
                <span className="login-feature-icon">
                  <Activity size={18} />
                </span>
                <div>
                  <strong>Predictive Intelligence</strong>
                  <small>Identify potential shipment risks</small>
                </div>
              </div>

              <div className="login-feature">
                <span className="login-feature-icon">
                  <Boxes size={18} />
                </span>
                <div>
                  <strong>Prescriptive Decisions</strong>
                  <small>Explore feasible operational actions</small>
                </div>
              </div>

              <div className="login-feature">
                <span className="login-feature-icon">
                  <ShieldCheck size={18} />
                </span>
                <div>
                  <strong>Controlled Access</strong>
                  <small>Secure, role-based authentication</small>
                </div>
              </div>
            </div>
          </div>

          <div className="login-intro-footer">
            CLOSED-LOOP PRESCRIPTIVE ANALYTICS
          </div>
        </div>

        <div className="login-form-side">
          <div className="login-card">
            <div className="login-card-icon">
              <LockKeyhole size={23} />
            </div>

            <span className="login-card-eyebrow">
              SECURE ACCESS
            </span>

            <h2>Welcome back</h2>
            <p className="login-card-description">
              Sign in to access your operational dashboard.
            </p>

            <form onSubmit={handleSubmit}>
              <div className="login-field">
                <label htmlFor="login-username">
                  Username
                </label>
                <input
                  id="login-username"
                  type="text"
                  placeholder="Enter your username"
                  value={username}
                  onChange={(event) =>
                    setUsername(event.target.value)
                  }
                  autoComplete="username"
                  autoFocus
                  required
                  disabled={loading}
                />
              </div>

              <div className="login-field">
                <label htmlFor="login-password">
                  Password
                </label>

                <div className="login-password-wrapper">
                  <input
                    id="login-password"
                    type={showPassword ? "text" : "password"}
                    placeholder="Enter your password"
                    value={password}
                    onChange={(event) =>
                      setPassword(event.target.value)
                    }
                    autoComplete="current-password"
                    required
                    disabled={loading}
                  />

                  <button
                    type="button"
                    className="login-password-toggle"
                    onClick={() =>
                      setShowPassword((current) => !current)
                    }
                    aria-label={
                      showPassword ? "Hide password" : "Show password"
                    }
                    disabled={loading}
                  >
                    {showPassword ? (
                      <EyeOff size={18} />
                    ) : (
                      <Eye size={18} />
                    )}
                  </button>
                </div>
              </div>

              {error && (
                <div className="login-error" role="alert">
                  {error}
                </div>
              )}

              <button
                type="submit"
                className="login-submit"
                disabled={loading}
              >
                <span>
                  {loading ? "Authenticating..." : "Sign in"}
                </span>
                {!loading && <ArrowRight size={18} />}
              </button>
            </form>

            <div className="login-security-note">
              <ShieldCheck size={15} />
              <span>Your session is protected with secure authentication.</span>
            </div>
          </div>

          <p className="login-copyright">
            © 2026 SupplyPrescript. All rights reserved.
          </p>
        </div>
      </section>
    </main>
  );
}

export default LoginPage;
