import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // host: true makes the app reachable from your phone on the same Wi-Fi
    host: true,
  },
});
