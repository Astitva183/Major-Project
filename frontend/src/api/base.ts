// Keep session cookies on the same loopback host as the UI.
const host = location.hostname === "localhost" ? "localhost" : "127.0.0.1";
export const BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://" + host + ":8000"
).replace(/\/+$/, "");

// Account requests have their own cookie and CSRF policy.
export const PUBLIC_REQUEST = {
  credentials: "omit",
  cache: "no-store",
  redirect: "error",
} as const satisfies RequestInit;

export const JSON_POST = {
  ...PUBLIC_REQUEST,
  method: "POST",
  headers: { "Content-Type": "application/json" },
} as const satisfies RequestInit;
