import type { CareerSummary, OccupationSource } from "./careerTypes";
import type { StudentProfile } from "./types";

export interface MatchReason {
  occupation_id: string;
  input_field: "interests" | "preferred_activities" | "subjects" | "skills";
  input_text: string;
  matched_term: string;
  matched_tokens: string[];
  match_method: "all_tokens" | "explicit_alias";
  fact_text: string;
  source_field: string;
  source_file: string;
  source_row: number | null;
  element_id: string | null;
  date: string | null;
  scale_id: string | null;
  value: number | null;
  contribution: number;
}

export interface RecommendationPreview {
  status: "ready" | "insufficient_information";
  persisted: false;
  message: string;
  method: string;
  suggestions: {
    occupation: CareerSummary;
    rank: number;
    interest_alignment: MatchReason[];
    existing_preparation: MatchReason[];
    reported_absence_context: MatchReason[];
    ranking_factors: {
      interest_alignment: number;
      existing_preparation: number;
    };
  }[];
  matched_occupation_count: number;
  input_notices: { input_field: string; input_text: string; reason: string }[];
  source: OccupationSource | null;
  generation: string | null;
  attribution: string | null;
  browse_url: "/#career";
}

const BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function previewRecommendations(
  profile: StudentProfile,
  signal: AbortSignal,
): Promise<RecommendationPreview> {
  const timeout = AbortSignal.timeout(30_000);
  try {
    const response = await fetch(`${BASE}/recommendations/preview`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(profile),
      signal: AbortSignal.any([signal, timeout]),
      cache: "no-store",
      credentials: "omit",
    });
    const body = await response.json();
    if (!response.ok)
      throw new Error(
        typeof body?.detail?.message === "string"
          ? body.detail.message
          : response.status === 422
            ? "Please edit and validate your profile again."
            : "Career exploration is unavailable. Please try again.",
      );
    if (
      !body ||
      !["ready", "insufficient_information"].includes(body.status) ||
      body.persisted !== false ||
      !Array.isArray(body.suggestions)
    )
      throw new Error(
        "The exploration service returned unexpected data. Please try again.",
      );
    return body as RecommendationPreview;
  } catch (error) {
    if (signal.aborted) throw error;
    if (timeout.aborted)
      throw new Error("Exploring careers took too long. Please try again.");
    if (error instanceof TypeError)
      throw new Error(
        "Could not reach career exploration. Check the backend and try again.",
      );
    if (error instanceof SyntaxError)
      throw new Error(
        "Career exploration returned unreadable data. Please try again.",
      );
    throw error;
  }
}
