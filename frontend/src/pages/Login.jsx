import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api, { errorMessage, saveLogin } from "../api";

export default function Login() {
  const navigate = useNavigate();
  const [mode, setMode] = useState("login"); // "login" or "register"
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(field) {
    return (e) => setForm({ ...form, [field]: e.target.value });
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const url = mode === "login" ? "/api/auth/login" : "/api/auth/register";
      const body = mode === "login" ? { email: form.email, password: form.password } : form;
      const { data } = await api.post(url, body);
      saveLogin(data);
      navigate("/dashboard");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-hero">
        <div className="brand brand-lg">
          <span className="brand-logo">Q</span>
          <span>QueueLess</span>
        </div>
        <h1>No more <span className="gradient-text">crowded</span> waiting rooms.</h1>
        <p>Patients scan a QR code, get a digital token and track their turn live on their phone.</p>
        <ul className="hero-points">
          <li>📱 QR-based digital tokens</li>
          <li>⏱️ Live wait-time estimates</li>
          <li>📺 Waiting-room display screen</li>
          <li>📊 Clinic analytics dashboard</li>
        </ul>
      </div>

      <div className="auth-card card">
        <h2>{mode === "login" ? "Clinic login" : "Register your clinic"}</h2>
        <form onSubmit={handleSubmit} className="form">
          {mode === "register" && (
            <label>
              Clinic name
              <input value={form.name} onChange={update("name")} placeholder="City Care Clinic" required />
            </label>
          )}
          <label>
            Email
            <input type="email" value={form.email} onChange={update("email")} placeholder="you@clinic.com" required />
          </label>
          <label>
            Password
            <input type="password" value={form.password} onChange={update("password")} minLength={6} required />
          </label>
          {error && <div className="alert alert-error">{error}</div>}
          <button className="btn btn-primary btn-block" disabled={loading}>
            {loading ? "Please wait..." : mode === "login" ? "Log in" : "Create account"}
          </button>
        </form>

        <p className="muted center">
          {mode === "login" ? "New clinic? " : "Already registered? "}
          <button className="link-btn" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
            {mode === "login" ? "Register here" : "Log in"}
          </button>
        </p>
        {mode === "login" && (
          <div className="demo-box">
            Demo account: <b>demo@queueless.com</b> / <b>demo1234</b>
          </div>
        )}
      </div>
    </div>
  );
}
