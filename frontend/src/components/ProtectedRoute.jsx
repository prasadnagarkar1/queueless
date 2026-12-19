import { Navigate } from "react-router-dom";

// If there is no login token, send the user to the login page
export default function ProtectedRoute({ children }) {
  const token = localStorage.getItem("token");
  return token ? children : <Navigate to="/login" replace />;
}
