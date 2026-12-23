import type { OccupationSource } from "./careerTypes";
import type { StudentProfile } from "./types";
import type { Roadmap } from "./roadmap";

export interface Session {
  username: string;
  storage: boolean;
  csrf: string;
  expires: number;
}

type Trace = {
  input_text: string;
  fact_text?: string;
  node_name?: string;
  source_file: string;
  source_row: number | null;
};
export type Activity = {
  resource: string;
  state: "not_started" | "in_progress" | "completed";
  milestone: number;
};
interface Saved {
  id: number;
  career: string;
  title: string;
  strategy: string;
  version: string;
  generation: string;
  created: number;
  ratings: Record<string, number>;
}
export type SavedItem = Saved &
  (
    | { kind: "bookmark" }
    | {
        kind: "recommendation";
        payload: {
          rank: number;
          source: OccupationSource;
          reasons?: Trace[];
          interest_alignment: Trace[];
          existing_preparation: Trace[];
        };
      }
    | {
        kind: "roadmap";
        payload: Roadmap;
        progress: Activity[];
        completed: number;
        outdated: boolean;
      }
  );
export interface Dashboard {
  profile: StudentProfile | null;
  items: SavedItem[];
}

const host = location.hostname === "localhost" ? "localhost" : "127.0.0.1";
const base = (
  import.meta.env.VITE_API_BASE_URL || "http://" + host + ":8000"
).replace(/\/+$/, "");
export class AccountError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}
export async function account<T = unknown>(
  path: string,
  session: Session | null,
  body?: unknown,
): Promise<T> {
  const response = await fetch(base + "/account/" + path, {
    method: body === undefined ? "GET" : "POST",
    headers: {
      "X-Student-Request": "1",
      ...(session ? { "X-CSRF-Token": session.csrf } : {}),
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body: JSON.stringify(body),
    credentials: "include",
    cache: "no-store",
    signal: AbortSignal.timeout(60000),
  });
  const data = await response.json();
  if (session && response.status === 401)
    window.dispatchEvent(new Event("private-expired"));
  if (session && response.ok)
    window.dispatchEvent(new Event("private-activity"));
  if (!response.ok)
    throw new AccountError(
      typeof data.detail === "string"
        ? data.detail
        : data.detail?.message || "Account request failed.",
      response.status,
    );
  return data;
}
