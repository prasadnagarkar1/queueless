/* Big-screen page for the TV in the waiting room. Refreshes every 5 seconds. */
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../api";
import usePolling from "../usePolling";

export default function Display() {
  const { clinicId } = useParams();
  const [board, setBoard] = useState(null);
  const [clock, setClock] = useState(new Date());

  usePolling(async () => {
    try {
      const { data } = await api.get(`/api/public/clinics/${clinicId}/display`);
      setBoard(data);
    } catch {
      /* keep showing the last data if the network blips */
    }
  }, 5000, [clinicId]);

  useEffect(() => {
    const id = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="display-page">
      <header className="display-header">
        <h1>{board?.clinic_name || "Loading..."}</h1>
        <div className="display-clock">{clock.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</div>
      </header>
      <div className="display-grid">
        {board?.doctors.map((d) => (
          <div key={d.doctor_name} className="display-card">
            <h2>{d.doctor_name}</h2>
            <p className="display-spec">{d.specialization}</p>
            <p className="display-label">NOW SERVING</p>
            <div className="display-number">{d.now_serving ? `#${d.now_serving}` : "—"}</div>
            <p className="display-label">UP NEXT</p>
            <div className="display-next">
              {d.up_next.length ? d.up_next.map((n) => <span key={n}>#{n}</span>) : <span className="dim">None</span>}
            </div>
          </div>
        ))}
      </div>
      <footer className="display-footer">Scan the QR code at reception to get your token · Powered by QueueLess</footer>
    </div>
  );
}
