import { Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Doctors from "./pages/Doctors.jsx";
import Analytics from "./pages/Analytics.jsx";
import JoinQueue from "./pages/JoinQueue.jsx";
import TokenStatus from "./pages/TokenStatus.jsx";
import Display from "./pages/Display.jsx";

// Admin pages share the navbar layout and require login
function AdminLayout({ children }) {
  return (
    <ProtectedRoute>
      <Navbar />
      <main className="container">{children}</main>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <Routes>
      {/* Admin (clinic staff) */}
      <Route path="/login" element={<Login />} />
      <Route path="/dashboard" element={<AdminLayout><Dashboard /></AdminLayout>} />
      <Route path="/doctors" element={<AdminLayout><Doctors /></AdminLayout>} />
      <Route path="/analytics" element={<AdminLayout><Analytics /></AdminLayout>} />

      {/* Public (patients + waiting-room screen) */}
      <Route path="/join/:clinicId" element={<JoinQueue />} />
      <Route path="/token/:code" element={<TokenStatus />} />
      <Route path="/display/:clinicId" element={<Display />} />

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
