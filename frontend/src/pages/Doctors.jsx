/* Manage doctors: add, activate/deactivate, delete. */
import { useEffect, useState } from "react";
import api, { errorMessage } from "../api";

const emptyForm = { name: "", specialization: "", avg_minutes: 10 };

export default function Doctors() {
  const [doctors, setDoctors] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState("");

  async function load() {
    try {
      const { data } = await api.get("/api/doctors");
      setDoctors(data);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => { load(); }, []);

  async function addDoctor(e) {
    e.preventDefault();
    setError("");
    try {
      await api.post("/api/doctors", {
        ...form,
        specialization: form.specialization || "General",
        avg_minutes: Number(form.avg_minutes),
      });
      setForm(emptyForm);
      load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function toggleActive(doctor) {
    await api.put(`/api/doctors/${doctor.id}`, { is_active: !doctor.is_active });
    load();
  }

  async function remove(doctor) {
    if (!window.confirm(`Delete ${doctor.name}? Their queue history will also be deleted.`)) return;
    await api.delete(`/api/doctors/${doctor.id}`);
    load();
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>Doctors</h1>
          <p className="muted">Each doctor has their own queue.</p>
        </div>
      </div>

      <div className="card">
        <h3>Add a doctor</h3>
        <form className="form-inline" onSubmit={addDoctor}>
          <input placeholder="Name (e.g. Dr. Neha Rao)" value={form.name}
                 onChange={(e) => setForm({ ...form, name: e.target.value })} required minLength={2} />
          <input placeholder="Specialization" value={form.specialization}
                 onChange={(e) => setForm({ ...form, specialization: e.target.value })} />
          <label className="inline-label">
            Avg. min/patient
            <input type="number" min={1} max={120} value={form.avg_minutes}
                   onChange={(e) => setForm({ ...form, avg_minutes: e.target.value })} />
          </label>
          <button className="btn btn-primary">Add</button>
        </form>
        {error && <div className="alert alert-error">{error}</div>}
      </div>

      <div className="card">
        <table className="table">
          <thead>
            <tr><th>Name</th><th>Specialization</th><th>Avg. minutes</th><th>Status</th><th></th></tr>
          </thead>
          <tbody>
            {doctors.map((d) => (
              <tr key={d.id}>
                <td><b>{d.name}</b></td>
                <td>{d.specialization}</td>
                <td>{d.avg_minutes} min</td>
                <td><span className={`badge ${d.is_active ? "badge-done" : "badge-skipped"}`}>{d.is_active ? "active" : "inactive"}</span></td>
                <td className="actions">
                  <button className="link-btn" onClick={() => toggleActive(d)}>{d.is_active ? "Deactivate" : "Activate"}</button>
                  <button className="link-btn danger" onClick={() => remove(d)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
