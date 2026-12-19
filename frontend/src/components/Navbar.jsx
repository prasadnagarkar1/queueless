import { NavLink, useNavigate } from "react-router-dom";
import { getClinic, logout } from "../api";

export default function Navbar() {
  const navigate = useNavigate();
  const clinic = getClinic();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <div className="brand">
          <span className="brand-logo">Q</span>
          <span>QueueLess</span>
        </div>
        <nav className="nav-links">
          <NavLink to="/dashboard">Live Queue</NavLink>
          <NavLink to="/doctors">Doctors</NavLink>
          <NavLink to="/analytics">Analytics</NavLink>
        </nav>
        <div className="nav-right">
          <span className="clinic-name">{clinic?.name}</span>
          <button className="btn btn-ghost" onClick={handleLogout}>Logout</button>
        </div>
      </div>
    </header>
  );
}
