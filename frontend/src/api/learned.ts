import { BASE } from "./base";
import type { CareerSummary, OccupationSource } from "./careerTypes";
import type { GraphReason } from "./graphRecommendations";
import type { StudentProfile } from "./types";

export const methods = {
  joint_ordinal: "Joint GCN–GMF · ordinal",
  joint_combined: "Joint GCN–GMF · ordinal + ranking",
  joint_kg_sum: "TransE joint · Sum",
  joint_kg_concat: "TransE joint · Concat",
  joint_kg_neighbor: "TransE joint · Neighbor",
  joint_kg_weighted: "TransE joint · Sum with weighted fusion",
  joint_kg_generated: "TransE joint · Sum with generated factors",
  gcn: "Conventional GCN · optimized",
  gmf: "GMF · factor model",
  fusion: "Legacy score fusion · GMF only",
  combined: "Legacy GMF + semantic graph · shared ranks",
};
export type Learned = keyof typeof methods;
export const PRIMARY = "joint_kg_weighted" satisfies Learned;
type Row = {
  occupation: CareerSummary;
  rank: number;
  rating: number;
  model_rank: number;
  semantic_rank: number | null;
  alignment: number | null;
  preparation: number | null;
  mean_rank: number | null;
  reasons: GraphReason[];
};
export type Preview = {
  strategy: Learned;
  generation: string;
  method: string;
  seed: number;
  checkpoint: string;
  semantic_available: boolean;
  catalogue_size: number;
  panel_size: number;
  source: OccupationSource;
  suggestions: Row[];
};
export type Inputs = {
  strategy: Learned;
  profile: StudentProfile;
  answers: number[];
};
export async function predict(
  inputs: Inputs,
  signal: AbortSignal,
): Promise<Preview> {
  const response = await fetch(BASE + "/recommendations/learned", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "omit",
    cache: "no-store",
    redirect: "error",
    body: JSON.stringify(
      inputs.strategy === PRIMARY
        ? { profile: inputs.profile, answers: inputs.answers }
        : inputs,
    ),
    signal: AbortSignal.any([signal, AbortSignal.timeout(120000)]),
  });
  const data = await response.json();
  if (!response.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check the catalogue, questionnaire and frozen models.",
    );
  if (
    data.strategy !== inputs.strategy ||
    !data.experimental ||
    data.persisted !== false ||
    data.panel_size !== 48 ||
    data.gcn_weight !== (inputs.strategy.startsWith("joint_") ? null : 0) ||
    !Array.isArray(data.suggestions) ||
    data.suggestions.length > 48 ||
    (inputs.strategy !== "combined" && data.suggestions.length !== 48) ||
    !data.suggestions.every(
      (item: Row, i: number) =>
        item.rank === i + 1 &&
        item.occupation?.occupation_id &&
        Number.isFinite(item.rating) &&
        item.rating >= 1 &&
        item.rating <= 5,
    )
  )
    throw Error("Unexpected experimental response. Please retry.");
  return data;
}
