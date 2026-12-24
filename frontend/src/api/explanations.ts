import type { Learned } from "./learned";
import { BASE } from "./base";
import type { EvidenceResponse } from "./evidence";
import type { GraphStrategy } from "./graphRecommendations";
import type { StudentProfile } from "./types";

export interface ExplanationInput {
  occupationId: string;
  generation: string;
  strategy:
    "skills_joint" | "profile" | "hybrid" | "lexical" | GraphStrategy | Learned;
  answers?: number[];
  profile: StudentProfile;
}

export interface Explanation {
  source: EvidenceResponse["source"];
  claims: {
    kind: "reason" | "reported_absence" | "reported_skill" | "unknown";
    text: string;
    citation: EvidenceResponse["passages"][number];
  }[];
}

export async function explain(
  { occupationId, profile, strategy, generation, answers }: ExplanationInput,
  consent: boolean,
  signal: AbortSignal,
): Promise<Explanation> {
  if (!consent) throw new Error("Consent required.");
  const response = await fetch(BASE + "/recommendations/explain", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      profile,
      answers,
      strategy,
      generation,
      occupation_id: occupationId,
      adult_consent: consent,
    }),
    credentials: "omit",
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.any([signal, AbortSignal.timeout(120_000)]),
  });
  const data = await response.json();
  if (!response.ok)
    throw new Error(data?.detail?.message || "Explanation unavailable.");
  if (
    data?.occupation_id !== occupationId ||
    data.generation !== generation ||
    data.persisted !== false ||
    !data.source ||
    !Array.isArray(data.claims) ||
    data.claims[0]?.kind !== "reason" ||
    data.claims.some(
      (claim: Explanation["claims"][number]) =>
        typeof claim.text !== "string" ||
        claim.citation?.occupation_id !== occupationId ||
        !claim.citation.evidence_id ||
        typeof claim.citation.excerpt !== "string" ||
        !Array.isArray(claim.citation.references),
    )
  )
    throw new Error("Unexpected explanation response.");
  return data;
}
