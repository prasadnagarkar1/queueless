/* Patient page opened by scanning the clinic's QR code. */
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api, { errorMessage } from "../api";

export default function JoinQueue() {
  const { clinicId } = useParams();
  const navigate = useNavigate();
  const [clinic, setClinic] = useState(null);
  const [form, setForm] = useState({ doctor_id: "", patient_name: "", patient_phone: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get(`/api/public/clinics/${clinicId}`)
      .then(({ data }) => setClinic(data))
      .catch((err) => setError(errorMessage(err)));
  }, [clinicId]);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const { data } = await api.post(`/api/public/clinics/${clinicId}/tokens`, {
        ...form,
        doctor_id: Number(form.doctor_id),
      });
      navigate(`/token/${data.public_code}`);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mobile-page">
      <div className="mobile-card card">
        <div className="brand"><span className="brand-logo">Q</span><span>QueueLess</span></div>
        {!clinic && !error && <p className="muted">Loading...</p>}
        {clinic && (
          <>
            <h2>{clinic.name}</h2>
            <p className="muted">Get your token and wait wherever you like. We'll show your turn live.</p>
            <form className="form" onSubmit={handleSubmit}>
              <p className="label">Choose a doctor</p>
              <div className="doctor-options">
                {clinic.doctors.map((d) => (
                  <label key={d.id} className={`doctor-option ${String(d.id) === form.doctor_id ? "selected" : ""}`}>
                    <input type="radio" name="doctor" value={d.id} required
                           onChange={(e) => setForm({ ...form, doctor_id: e.target.value })} />
                    <div>
                      <b>{d.name}</b>
                      <small>{d.specialization}</small>
                    </div>
                    <span className="pill">{d.waiting_count} waiting</span>
                  </label>
                ))}
              </div>
              <label>
                Your name
                <input value={form.patient_name} minLength={2} required
                       onChange={(e) => setForm({ ...form, patient_name: e.target.value })} />
              </label>
              <label>
                Mobile number
                <input value={form.patient_phone} inputMode="numeric" pattern="[0-9]{10}" maxLength={10}
                       placeholder="10-digit number" required
                       onChange={(e) => setForm({ ...form, patient_phone: e.target.value.replace(/\D/g, "") })} />
              </label>
              {error && <div className="alert alert-error">{error}</div>}
              <button className="btn btn-primary btn-block btn-lg" disabled={loading}>
                {loading ? "Getting token..." : "Get my token"}
              </button>
            </form>
          </>
        )}
        {!clinic && error && <div className="alert alert-error">{error}</div>}
      </div>
    </div>
  );
}
