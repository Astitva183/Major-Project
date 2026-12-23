// Keep session cookies on the same loopback host as the UI.
const host = location.hostname === "localhost" ? "localhost" : "127.0.0.1";
export const BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://" + host + ":8000"
).replace(/\/+$/, "");
