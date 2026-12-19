/* Analytics dashboard: numbers + charts from the /api/stats endpoint. */
import { useEffect, useState } from "react";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import api, { errorMessage } from "../api";

// Chart colours for the dark theme
const COLORS = {
  teal: "#2dd4bf",
  indigo: "#818cf8",
  grid: "#232d45",
  axis: "#8b97b0",
};

// Shared dark tooltip style for both charts
const tooltipProps = {
  contentStyle: { background: "#171f31", border: "1px solid #2f3b5a", borderRadius: 10, color: "#e7ecf5" },
  labelStyle: { color: "#8b97b0" },
  cursor: { fill: "rgba(255,255,255,0.04)", stroke: "#2f3b5a" },
};
const axisProps = { tickLine: false, axisLine: false, tick: { fill: COLORS.axis, fontSize: 12 } };

function StatCard({ label, value, hint, color }) {
  return (
    <div className={`card stat-card stat-${color}`}>
      <p className="label">{label}</p>
      <div className="stat-value">{value}</div>
      {hint && <p className="muted small">{hint}</p>}
    </div>
  );
}

export default function Analytics() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/api/stats").then(({ data }) => setStats(data)).catch((err) => setError(errorMessage(err)));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!stats) return <p className="muted">Loading analytics...</p>;

  const { today } = stats;

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>Analytics</h1>
          <p className="muted">How your clinic is doing today and this week.</p>
        </div>
      </div>

      <div className="grid-4">
        <StatCard color="teal" label="Patients today" value={today.total} />
        <StatCard color="green" label="Served" value={today.served} hint={`${today.skipped} no-shows`} />
        <StatCard color="amber" label="Still waiting" value={today.waiting} />
        <StatCard color="indigo" label="Avg. wait today" value={`${today.avg_wait_minutes} min`} hint="Token to doctor call" />
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>Patients – last 7 days</h3>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={stats.last_7_days}>
              <defs>
                <linearGradient id="tealFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={COLORS.teal} stopOpacity={0.35} />
                  <stop offset="100%" stopColor={COLORS.teal} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={COLORS.grid} />
              <XAxis dataKey="date" {...axisProps} />
              <YAxis allowDecimals={false} {...axisProps} />
              <Tooltip {...tooltipProps} />
              <Area type="monotone" dataKey="patients" stroke={COLORS.teal} strokeWidth={3}
                    fill="url(#tealFill)" dot={{ r: 4, fill: "#0a0e17", stroke: COLORS.teal, strokeWidth: 2 }} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3>Busiest hours (last 7 days)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={stats.busiest_hours}>
              <defs>
                <linearGradient id="barFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={COLORS.indigo} />
                  <stop offset="100%" stopColor={COLORS.indigo} stopOpacity={0.45} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={COLORS.grid} />
              <XAxis dataKey="hour" {...axisProps} />
              <YAxis allowDecimals={false} {...axisProps} />
              <Tooltip {...tooltipProps} />
              <Bar dataKey="patients" fill="url(#barFill)" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <h3>Doctors today</h3>
        <table className="table">
          <thead><tr><th>Doctor</th><th>Served</th><th>Waiting</th></tr></thead>
          <tbody>
            {stats.per_doctor.map((d) => (
              <tr key={d.doctor}>
                <td><b>{d.doctor}</b></td>
                <td><span className="badge badge-done">{d.served}</span></td>
                <td><span className="badge badge-waiting">{d.waiting}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
