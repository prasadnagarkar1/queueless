/*
  Live Queue page (admin).
  - Pick a doctor, see today's tokens
  - "Call Next" finishes the current patient and calls the next one
  - "Skip" marks a no-show
  - Refreshes every 5 seconds so new patients appear automatically
*/
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage, getClinic } from "../api";
import usePolling from "../usePolling";

function formatTime(iso) {
  return iso ? new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "—";
}

export default function Dashboard() {
  const clinic = getClinic();
  const [doctors, setDoctors] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [tokens, setTokens] = useState([]);
  const [qr, setQr] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loaded, setLoaded] = useState(false);

  // Load doctors + QR once when the page opens
  useEffect(() => {
    api.get("/api/doctors").then(({ data }) => {
      const active = data.filter((d) => d.is_active);
      setDoctors(active);
      if (active.length) setSelectedId(active[0].id);
    }).catch((err) => setError(errorMessage(err)))
      .finally(() => setLoaded(true));

    api.get("/api/queue/qr").then(({ data }) => setQr(data)).catch(() => {});
  }, []);

  // Refresh the selected doctor's queue every 5 seconds
  usePolling(async () => {
    if (!selectedId) return;
    try {
      const { data } = await api.get(`/api/queue/${selectedId}`);
      setTokens(data);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, 5000, [selectedId]);

  async function refresh() {
    const { data } = await api.get(`/api/queue/${selectedId}`);
    setTokens(data);
  }

  async function callNext() {
    setBusy(true);
    try {
      await api.post(`/api/queue/${selectedId}/next`);
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function skip(tokenId) {
    try {
      await api.post(`/api/queue/tokens/${tokenId}/skip`);
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  const serving = tokens.find((t) => t.status === "serving");
  const waiting = tokens.filter((t) => t.status === "waiting");
  const finished = tokens.filter((t) => t.status === "done" || t.status === "skipped");

  if (!loaded) return <p className="muted">Loading...</p>;

  if (!doctors.length && !error) {
    return (
      <div className="card empty">
        <h2>No active doctors yet</h2>
        <p>Add a doctor first, then patients can join their queue.</p>
        <Link className="btn btn-primary" to="/doctors">Add a doctor</Link>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <div className="page-head">
        <div>
          <h1>Live Queue</h1>
          <p className="muted">Updates automatically every 5 seconds</p>
        </div>
        <a className="btn btn-ghost" href={`/display/${clinic?.id}`} target="_blank" rel="noreferrer">
          📺 Open waiting-room display
        </a>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="tabs">
        {doctors.map((d) => (
          <button key={d.id} className={`tab ${d.id === selectedId ? "active" : ""}`} onClick={() => setSelectedId(d.id)}>
            {d.name}
            <small>{d.specialization}</small>
          </button>
        ))}
      </div>

      <div className="grid-3">
        <div className="card serving-card">
          <p className="label">Now serving</p>
          <div className="big-number">{serving ? `#${serving.token_number}` : "—"}</div>
          <p className="muted">{serving ? serving.patient_name : "Nobody is being served"}</p>
          <div className="row gap">
            <button className="btn btn-primary btn-lg" onClick={callNext} disabled={busy || (!serving && !waiting.length)}>
              {waiting.length ? "Call Next ▶" : serving ? "Finish current ✓" : "Queue empty"}
            </button>
            {serving && <button className="btn btn-danger-ghost" onClick={() => skip(serving.id)}>No-show</button>}
          </div>
        </div>

        <div className="card stat-mini">
          <p className="label">Waiting</p>
          <div className="big-number">{waiting.length}</div>
          <p className="muted">{finished.length} finished today</p>
        </div>

        <div className="card qr-card">
          <p className="label">Patient QR code</p>
          {qr?.image_base64 ? (
            <img src={`data:image/png;base64,${qr.image_base64}`} alt="Clinic QR code" />
          ) : (
            <p className="muted small">QR service offline. Share this link instead:</p>
          )}
          {qr && <a className="small" href={qr.join_url} target="_blank" rel="noreferrer">{qr.join_url}</a>}
        </div>
      </div>

      <div className="card">
        <h3>Today's tokens</h3>
        {tokens.length === 0 ? (
          <p className="muted">No patients yet today.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th>Token</th><th>Patient</th><th>Phone</th><th>Joined</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {[...tokens].reverse().map((t) => (
                <tr key={t.id} className={t.status === "serving" ? "row-highlight" : ""}>
                  <td><b>#{t.token_number}</b></td>
                  <td>{t.patient_name}</td>
                  <td>{t.patient_phone}</td>
                  <td>{formatTime(t.created_at)}</td>
                  <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
                  <td>{t.status === "waiting" && <button className="link-btn danger" onClick={() => skip(t.id)}>Skip</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
