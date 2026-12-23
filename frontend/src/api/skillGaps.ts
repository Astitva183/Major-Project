import type { OccupationSource } from "./careerTypes";
import type { SkillPossession, StudentSkill } from "./types";

export interface Comparison {
  element_id: string;
  name: string;
  description: string | null;
  status: SkillPossession;
  basis: "self_reported" | "unreported" | "conflicting_reports";
  evidence: {
    importance: number;
    source_file: string;
    source_row: number;
    date: string;
    scale_id: "IM";
  };
}

export interface Analysis {
  title: string;
  generation: string;
  occupation_id: string;
  status: "ready" | "insufficient_evidence";
  source: OccupationSource;
  comparisons: Comparison[];
  learning_need_ids: string[];
  outside_evidence: string[];
  unresolved: {
    input: string;
    status: "ambiguous" | "candidates" | "unmapped";
    candidates: { name: string; element_id: string }[];
  }[];
}

const BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function compareSkills(
  occupationId: string,
  generation: string | undefined,
  skills: StudentSkill[],
  signal: AbortSignal,
): Promise<Analysis> {
  const response = await fetch(
    BASE + "/careers/" + encodeURIComponent(occupationId) + "/skill-gaps",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ generation, profile: { skills } }),
      signal: AbortSignal.any([signal, AbortSignal.timeout(30000)]),
      cache: "no-store",
      credentials: "omit",
    },
  );
  const data = await response.json();
  if (!response.ok)
    throw new Error(
      data?.detail?.message ||
        "Could not compare these skills. Review your profile and retry.",
    );
  if (
    data?.method !== "occupational-skill-comparison-v1" ||
    data.persisted !== false ||
    data.occupation_id !== occupationId ||
    !data.generation ||
    (generation !== undefined &&
      ![data.generation, data.graph_generation].includes(generation)) ||
    !data.source ||
    !Array.isArray(data.comparisons) ||
    !Array.isArray(data.learning_need_ids) ||
    !Array.isArray(data.unresolved) ||
    !Array.isArray(data.outside_evidence) ||
    data.status !==
      (data.comparisons.length ? "ready" : "insufficient_evidence") ||
    data.comparisons.some(
      (row: Comparison) =>
        !["has_skill", "does_not_have_skill", "unknown"].includes(row.status) ||
        row.evidence?.scale_id !== "IM" ||
        !Number.isFinite(row.evidence.importance),
    ) ||
    data.unresolved.some(
      (row: Analysis["unresolved"][number]) => !Array.isArray(row.candidates),
    )
  )
    throw new Error("Unexpected skill comparison response.");
  return data;
}
