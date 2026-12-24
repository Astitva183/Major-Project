import { useContext, useEffect, useState } from "react";
import {
  methods,
  PRIMARY,
  predict,
  type Inputs,
  type Preview,
} from "../api/learned";
import { AccountContext, Save } from "../components/Account";
import { EvidencePanel } from "../components/EvidencePanel";
import { ExplanationPanel } from "../components/ExplanationPanel";
import { SkillGapPanel } from "../components/SkillGapPanel";
import { SourceNote } from "../components/SourceNote";
import { GraphReasons } from "./GraphResultsPage";

export function LearnedResults({ strategy, profile, answers }: Inputs) {
  const { session } = useContext(AccountContext);
  const primary = strategy === PRIMARY;
  const [data, setData] = useState<Preview>();
  const [error, setError] = useState("");
  const [limit, setLimit] = useState(8);
  const [attempt, setAttempt] = useState(0);
  const complete = answers.length === 60 && answers.every(Boolean);
  useEffect(() => {
    setData(undefined);
    setError("");
    setLimit(8);
    if (!complete) return;
    const controller = new AbortController();
    predict({ profile, strategy, answers }, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setData(result);
      })
      .catch((e) => {
        if (!controller.signal.aborted)
          setError(
            e instanceof Error ? e.message : "Local inference unavailable.",
          );
      });
    return () => controller.abort();
  }, [profile, strategy, answers, attempt, complete]);
  const combined = strategy === "combined";
  return (
    <section className="career-page learned">
      <div className="eyebrow">
        {primary
          ? "RESEARCH ONLY · GCN–GMF INTEREST PREDICTION"
          : "RESEARCH COMPARISON"}
      </div>
      <h1>
        {primary ? "Your occupational interest ranking" : methods[strategy]}
      </h1>
      <p>
        These 1–5 predictions estimate reported interest from questionnaire
        answers. They do not measure career suitability, ability or employment
        probability. Only 48 provisional occupation mappings are supported.
      </p>
      <div className="preview-actions">
        <a className="button" href="#profile">
          Edit profile and questionnaire
        </a>
        <a className="button" href="#career">
          Browse all occupations
        </a>
      </div>
      {!complete ? (
        <p role="status">
          Complete all 60 questionnaire items to see predictions. A fictional
          preset also works.
        </p>
      ) : error ? (
        <div role="alert" className="error-panel">
          {error}{" "}
          <button
            className="button"
            onClick={() => {
              setError("");
              setAttempt((n) => n + 1);
            }}
          >
            Try again
          </button>
        </div>
      ) : !data ? (
        <p role="status">Calculating interest with the frozen model…</p>
      ) : (
        <>
          <div className="learned-policy">
            <strong>
              {data.suggestions.length} ranked · {data.panel_size} in the model
              panel · {data.catalogue_size.toLocaleString("en-US")} in O*NET
            </strong>
            <p>
              {strategy.startsWith("joint_kg_")
                ? strategy === "joint_kg_weighted"
                  ? "Only your six academic scores determine this research order. Select a title for details, inspect the evidence or compare skills to plan your next step."
                  : strategy === "joint_kg_generated"
                    ? "Both branches use two-hop graph inputs or generated factors. This variant ranked substantially lower in development."
                    : "Two-hop relation weighting with Word2Vec-initialized TransE. Graph and GMF products are concatenated. Inferred links are not evidence."
                : strategy.startsWith("joint_")
                  ? "The earlier MiniLM model uses six domain means to weight graph neighbors. It joins the graph and GMF interactions before a single prediction head."
                  : strategy === "gcn"
                    ? "Conventional GCN uses six domain means and fixed graph representations."
                    : "Standalone GMF uses the 60 keyed answers and six domain means."}{" "}
              {(strategy === "fusion" || combined) &&
                "Validation chose 0% GCN and 100% GMF. Fusion therefore gives the same predictions as GMF."}
            </p>
            {!primary && (
              <>
                <p>
                  {combined
                    ? "Only shared matches appear. Rank each list again within this intersection, average both positions, then sort lowest first. Ties use occupation code."
                    : "The model orders all supported occupations. Semantic matches from your profile are shown separately and do not change the model order."}
                </p>
                <p>
                  Semantic matching orders by interest and activity points, then
                  preparation points. These points and the predicted rating have
                  different scales.
                </p>
                {!data.semantic_available && (
                  <p>
                    Semantic comparison unavailable. The model ranking is
                    unchanged.
                  </p>
                )}
              </>
            )}
            {!session?.storage && (
              <p>
                <a href="#dashboard">
                  {session ? "Enable storage" : "Sign in"}
                </a>{" "}
                to save rankings and bookmarks.
              </p>
            )}
            <details>
              <summary>Model and source details</summary>
              {primary && (
                <p>
                  Two graph layers use Word2Vec-initialized TransE. The joint
                  model averages graph and GMF interaction vectors before
                  predicting interest.
                </p>
              )}
              <small>
                {data.method} · seed {data.seed} · checkpoint{" "}
                {data.checkpoint.slice(0, 12)}
              </small>
              <SourceNote source={data.source} />
            </details>
          </div>
          {!data.suggestions.length && (
            <p role="status">
              No shared matches. Try more specific interests or select a single
              model.
            </p>
          )}
          <ol className="career-results preview-results">
            {data.suggestions.slice(0, limit).map((item) => {
              const code = item.occupation.occupation_id;
              return (
                <li key={code} data-code={code}>
                  <span className="small-muted">
                    {primary
                      ? "O*NET " + code
                      : "Rank " + item.rank + " · " + code}
                    {item.mean_rank !== null &&
                      " · mean rank " + item.mean_rank}
                  </span>
                  <h2>
                    <a href={"#career/" + code + "?from=results"}>
                      {item.occupation.title}
                    </a>
                  </h2>
                  <div className="learned-metrics">
                    <div>
                      <strong>Predicted interest · #{item.model_rank}</strong>
                      <span>{item.rating.toFixed(2)} / 5</span>
                    </div>
                    {!primary && (
                      <div>
                        <strong>
                          Semantic match
                          {item.semantic_rank !== null &&
                            " · #" + item.semantic_rank}
                        </strong>
                        <span>
                          {item.semantic_rank === null
                            ? data.semantic_available
                              ? "No supported path"
                              : "Unavailable"
                            : "Interest " +
                              item.alignment?.toFixed(2) +
                              " · preparation " +
                              item.preparation?.toFixed(2)}
                        </span>
                      </div>
                    )}
                  </div>
                  <p>{item.occupation.description}</p>
                  {item.reasons.length > 0 && (
                    <details className="career-group">
                      <summary>Inspect semantic matches</summary>
                      <GraphReasons reasons={item.reasons} />
                    </details>
                  )}
                  <EvidencePanel occupationId={code} />
                  <ExplanationPanel
                    profile={profile}
                    answers={answers}
                    strategy={strategy}
                    generation={data.generation}
                    occupationId={code}
                  />
                  {session?.storage && (
                    <Save
                      path="recommendation"
                      label="Save experimental recommendation"
                      body={{
                        profile,
                        answers,
                        strategy,
                        occupation_id: code,
                        generation: data.generation,
                      }}
                    />
                  )}
                  <SkillGapPanel
                    showBookmark={!!session?.storage}
                    occupationId={code}
                    generation={data.generation}
                    skills={profile.skills}
                  />
                </li>
              );
            })}
          </ol>
          {limit < data.suggestions.length && (
            <button
              className="button primary"
              onClick={() => setLimit((n) => n + 8)}
            >
              Show more occupations
            </button>
          )}
        </>
      )}
    </section>
  );
}
