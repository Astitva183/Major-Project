import type { CareerDetailResponse, CareerListResponse } from "./careerTypes";

const BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

async function get<T>(path: string, signal: AbortSignal): Promise<T> {
  const timeout = AbortSignal.timeout(30_000);
  try {
    const response = await fetch(`${BASE}${path}`, {
      signal: AbortSignal.any([signal, timeout]),
      cache: "no-store",
      credentials: "omit",
    });
    const body = await response.json();
    if (!response.ok) {
      throw new Error(
        typeof body?.detail?.message === "string"
          ? body.detail.message
          : "Career browsing is unavailable. Please try again.",
      );
    }
    return body as T;
  } catch (error) {
    if (signal.aborted) throw error;
    if (error instanceof SyntaxError)
      throw new Error(
        "Career browsing returned unreadable data. Please try again.",
      );
    if (timeout.aborted)
      throw new Error("Loading careers took too long. Please try again.");
    if (error instanceof TypeError)
      throw new Error(
        "Could not reach career browsing. Check the backend and try again.",
      );
    throw error;
  }
}

export const listCareers = (q: string, page: number, signal: AbortSignal) =>
  get<CareerListResponse>(
    `/careers?${new URLSearchParams({ q, page: String(page), page_size: "20" })}`,
    signal,
  );

export const getCareer = (id: string, signal: AbortSignal) =>
  get<CareerDetailResponse>(`/careers/${encodeURIComponent(id)}`, signal);
