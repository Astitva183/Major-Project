import type { CareerSummary, OccupationSource } from "./careerTypes";
import type { StudentProfile } from "./types";

export type GraphStrategy = "graph" | "semantic_graph";

export interface GraphReason {
  input_field: string;
  input_text: string;
  node_uid: string;
  node_kind: string;
  node_name: string;
  element_id: string;
  relationship: string;
  source_file: string;
  source_row: number;
  scale_id: string | null;
  value: number | null;
  date: string | null;
  match: "exact" | "lexical" | "semantic";
  similarity: number | null;
  observation_weight: number;
  contribution: number;
}

export interface GraphPreview {
  status: "ready" | "insufficient_information";
  persisted: false;
  method: string;
  graph_generation: string;
  source: OccupationSource;
  attribution: string;
  embedding_model: string | null;
  embedding_revision: string | null;
  message: string;
  suggestions: {
    occupation: CareerSummary;
    rank: number;
    interest_alignment: number;
    existing_preparation: number;
    reasons: GraphReason[];
  }[];
  input_notices: {
    input_field: string;
    input_text: string;
    reason: string;
  }[];
}

const BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function previewGraphRecommendations(
  profile: StudentProfile,
  strategy: GraphStrategy,
  signal: AbortSignal,
): Promise<GraphPreview> {
  const timeout = AbortSignal.timeout(120_000);
  try {
    const response = await fetch(`${BASE}/recommendations/graph`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ profile, strategy }),
      signal: AbortSignal.any([signal, timeout]),
      cache: "no-store",
      credentials: "omit",
    });
    const body = await response.json();
    if (!response.ok) {
      throw new Error(
        typeof body?.detail?.message === "string"
          ? body.detail.message
          : "Graph exploration is unavailable. Check the profile and try again.",
      );
    }
    const expected =
      strategy === "graph"
        ? "graph-exploration-v1"
        : "semantic-graph-exploration-v1";
    if (
      !body ||
      body.method !== expected ||
      body.persisted !== false ||
      !["ready", "insufficient_information"].includes(body.status) ||
      !Array.isArray(body.suggestions) ||
      !Array.isArray(body.input_notices) ||
      !body.source
    ) {
      throw new Error("The graph service returned unexpected data.");
    }
    return body as GraphPreview;
  } catch (error) {
    if (signal.aborted) throw error;
    if (timeout.aborted)
      throw new Error("Graph loading took too long. Try again.");
    if (error instanceof TypeError || error instanceof SyntaxError)
      throw new Error(
        "Could not read the graph service response. Check the backend.",
      );
    throw error;
  }
}
