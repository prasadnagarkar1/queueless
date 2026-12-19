/* Patient's live token page. Refreshes every 5 seconds. */
import { useState } from "react";
import { useParams } from "react-router-dom";
import api, { errorMessage } from "../api";
import usePolling from "../usePolling";

const MESSAGES = {
  waiting: "Please wait – we'll update this page automatically.",
  serving: "It's your turn! Please go to the doctor's cabin now.",
  done: "Your visit is complete. Get well soon! 💚",
  skipped: "Your token was skipped. Please contact the reception.",
};

export default function TokenStatus() {
  const { code } = useParams();
  const [info, setInfo] = useState(null);
  const [error, setError] = useState("");

  usePolling(async () => {
    try {
      const { data } = await api.get(`/api/public/tokens/${code}`);
      setInfo(data);
      setError("");
    } catch (err) {
      setError(errorMessage(err));
    }
  }, 5000, [code]);

  if (!info) {
    return (
      <div className="mobile-page">
        <div className="mobile-card card">{error ? <div className="alert alert-error">{error}</div> : <p>Loading...</p>}</div>
      </div>
    );
  }

  return (
    <div className="mobile-page">
      <div className={`mobile-card card token-card status-${info.status}`}>
        <p className="muted">{info.clinic_name} · {info.doctor_name}</p>
        <p className="label">Your token</p>
        <div className="token-number">#{info.token_number}</div>
        <span className={`badge badge-${info.status} badge-lg`}>{info.status}</span>
        <p className="status-message">{MESSAGES[info.status]}</p>

        {info.status === "waiting" && (
          <div className="token-stats">
            <div><span>Now serving</span><b>{info.now_serving ? `#${info.now_serving}` : "—"}</b></div>
            <div><span>People ahead</span><b>{info.people_ahead}</b></div>
            <div><span>Est. wait</span><b>~{info.estimated_wait_minutes} min</b></div>
          </div>
        )}
        <p className="muted small live-dot">Live · updates every 5 seconds</p>
        {error && <p className="small danger">Connection issue, retrying…</p>}
      </div>
    </div>
  );
}
