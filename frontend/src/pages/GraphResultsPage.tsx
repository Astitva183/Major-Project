import { useEffect, useState } from "react";
import {
  previewGraphRecommendations,
  type GraphPreview,
  type GraphReason,
  type GraphStrategy,
} from "../api/graphRecommendations";
import type { StudentProfile } from "../api/types";
import { Save } from "../components/Account";
import { SkillGapPanel } from "../components/SkillGapPanel";
import { ExplanationPanel } from "../components/ExplanationPanel";
import { EvidencePanel } from "../components/EvidencePanel";
import { SourceNote } from "../components/SourceNote";

const labels: Record<string, string> = {
  interests: "Interest",
  preferred_activities: "Preferred activity",
  subjects: "Studied subject (exposure)",
  skills: "Self-reported skill",
};

export const notices: Record<string, string> = {
  broad_match:
    "This input connects to more than half the catalogue and was excluded from graph scoring.",
  no_supported_match: "No supported, unambiguous graph match was found.",
  unknown_skill: "Unknown skill possession was not scored.",
  reported_absence:
    "Reported absence was not scored or used to exclude careers.",
  too_broad: "Try a more specific term.",
  negated_or_ambiguous: "Negative or ambiguous wording was not scored.",
  duplicate_term: "Equivalent input was counted once.",
};

export function GraphReasons({ reasons }: { reasons: GraphReason[] }) {
  if (!reasons.length)
    return (
      <p>
        No supported match in this dimension; this does not indicate a deficit.
      </p>
    );
  return (
    <ul className="match-reasons">
      {reasons.map((reason, index) => (
        <li key={`${reason.node_uid}-${index}`}>
          <div className="concept-path">
            <span>
              <strong>
                {labels[reason.input_field] ?? reason.input_field}:
              </strong>{" "}
              “{reason.input_text}”
            </span>
            <span aria-hidden="true">→</span>
            <span>
              <span className="sr-only">Matched graph concept </span>
              <strong>{reason.node_name}</strong> ({reason.node_kind})
            </span>
          </div>
          <details>
            <summary>Inspect source and ranking factor</summary>
            <p>
              Relationship:{" "}
              {reason.relationship.replaceAll("_", " ").toLowerCase()}.
            </p>
            <p>
              Match: {reason.match}
              {reason.similarity !== null
                ? ` (cosine similarity ${reason.similarity.toFixed(3)})`
                : ""}
              .
            </p>
            <p>
              {reason.source_file}, row {reason.source_row}, element{" "}
              {reason.element_id}.
              {reason.scale_id
                ? ` Source rating: ${reason.scale_id} ${reason.value}, observed ${reason.date}.`
                : ""}
            </p>
            <p>
              Normalized observation weight:{" "}
              {reason.observation_weight.toFixed(3)}. Contribution:{" "}
              {reason.contribution.toFixed(3)}.
            </p>
          </details>
        </li>
      ))}
    </ul>
  );
}

export function GraphResultsPage({
  profile,
  strategy,
}: {
  profile: StudentProfile;
  strategy: GraphStrategy;
}) {
  const [loaded, setLoaded] = useState<{
    profile: StudentProfile;
    strategy: GraphStrategy;
    data?: GraphPreview;
    error?: string;
  } | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    previewGraphRecommendations(profile, strategy, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setLoaded({ profile, strategy, data });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted)
          setLoaded({
            profile,
            strategy,
            error:
              error instanceof Error
                ? error.message
                : "Graph exploration is unavailable.",
          });
      });
    return () => controller.abort();
  }, [profile, strategy, attempt]);
  const current =
    loaded?.profile === profile && loaded?.strategy === strategy
      ? loaded
      : null;
  const data = current?.data;
  return (
    <section
      className="career-page preview-page"
      aria-busy={!current}
      aria-labelledby="graph-title"
    >
      <header className="page-intro">
        <h1 id="graph-title">Career possibilities to explore</h1>
        <p className="intro">
          {strategy === "semantic_graph"
            ? "Semantic matching connects your interests to occupational graph concepts."
            : "Graph matching connects your inputs to occupational skills, interests and activities."}{" "}
          This is an unvalidated exploration baseline, not a suitability
          assessment.
        </p>
      </header>
      <div className="preview-actions">
        <a className="button" href="#profile">
          Edit your profile
        </a>
        <a className="button" href="#career">
          Browse all careers
        </a>
      </div>
      <p className="career-state">
        Exploration does not save your profile. Interest alignment and reported
        preparation stay separate; Indian eligibility has not been assessed.
      </p>
      {!current ? (
        <p role="status">
          Loading occupational graph and finding supported matches. Initial
          loading may take a minute.
        </p>
      ) : null}
      {current?.error ? (
        <div className="error-panel" role="alert">
          <h2>Graph exploration unavailable</h2>
          <p>{current.error}</p>
          {strategy === "semantic_graph" ? (
            <p>
              Choose Graph matching if the local embedding index is not ready.
            </p>
          ) : null}
          <button
            className="button primary"
            type="button"
            onClick={() => {
              setLoaded(null);
              setAttempt((value) => value + 1);
            }}
          >
            Try again
          </button>
        </div>
      ) : null}
      {data ? (
        <>
          <p role="status">{data.message}</p>
          <SourceNote source={data.source} />
          {data.embedding_model ? (
            <p className="small-muted">Encoder: {data.embedding_model}</p>
          ) : null}
          {data.input_notices.length ? (
            <details className="career-group">
              <summary>Inputs to review</summary>
              <ul>
                {data.input_notices.map((notice, index) => (
                  <li key={index}>
                    <strong>{notice.input_text}</strong> —{" "}
                    {notices[notice.reason] ?? notice.reason}
                  </li>
                ))}
              </ul>
            </details>
          ) : null}
          {data.status === "insufficient_information" ? (
            <div className="career-state">
              <h2>Try more specific inputs</h2>
              <p>No generic careers were substituted.</p>
            </div>
          ) : null}
          <ol className="career-results preview-results">
            {data.suggestions.map((item) => (
              <li key={item.occupation.occupation_id}>
                <span className="small-muted">
                  Exploration {item.rank} · {item.occupation.occupation_id}
                </span>
                <h2>
                  <a
                    href={`#career/${encodeURIComponent(item.occupation.occupation_id)}?from=results`}
                  >
                    {item.occupation.title}
                  </a>
                </h2>
                <p>
                  {item.occupation.description ??
                    "No description reported in this source."}
                </p>
                <h3>Interest and activity alignment</h3>
                <GraphReasons
                  reasons={item.reasons.filter((reason) =>
                    ["interests", "preferred_activities"].includes(
                      reason.input_field,
                    ),
                  )}
                />
                <h3>Existing preparation</h3>
                <GraphReasons
                  reasons={item.reasons.filter(
                    (reason) =>
                      !["interests", "preferred_activities"].includes(
                        reason.input_field,
                      ),
                  )}
                />
                {data.graph_generation && (
                  <>
                    <Save
                      path="recommendation"
                      label="Save recommendation"
                      body={{
                        profile,
                        occupation_id: item.occupation.occupation_id,
                        strategy: strategy,
                        generation: data.graph_generation,
                      }}
                    />
                    <SkillGapPanel
                      occupationId={item.occupation.occupation_id}
                      generation={data.graph_generation}
                      skills={profile.skills}
                    />
                    <ExplanationPanel
                      profile={profile}
                      occupationId={item.occupation.occupation_id}
                      generation={data.graph_generation}
                      strategy={strategy}
                    />
                  </>
                )}
                <EvidencePanel occupationId={item.occupation.occupation_id} />
              </li>
            ))}
          </ol>
          <p className="small-muted">
            Method: {data.method}. Source ratings and similarity are ranking
            factors, not ratings of you.
          </p>
        </>
      ) : null}
    </section>
  );
}
