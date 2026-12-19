/*
  One central Axios instance for every API call.

  - baseURL comes from the .env file
  - An "interceptor" automatically adds the JWT login token to every request
  - If the server says 401 (login expired), we log the user out
*/
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginCall = error.config?.url?.includes("/api/auth/");
    if (error.response?.status === 401 && !isLoginCall) {
      logout();
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

// Turns any API error into a readable message
export function errorMessage(error) {
  const detail = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => d.msg).join(", ");
  if (!error.response) return "Cannot reach the server. Is the backend running?";
  return "Something went wrong. Please try again.";
}

export function saveLogin(data) {
  localStorage.setItem("token", data.access_token);
  localStorage.setItem("clinic", JSON.stringify({ id: data.clinic_id, name: data.clinic_name }));
}

export function getClinic() {
  const raw = localStorage.getItem("clinic");
  return raw ? JSON.parse(raw) : null;
}

export function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("clinic");
}

export default api;
