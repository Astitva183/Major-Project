import { useContext, useEffect, useState } from "react";
import { BASE } from "../api/base";
import type { StudentProfile } from "../api/types";
import type { GraphPreview } from "../api/graphRecommendations";
import { AccountContext, Save } from "../components/Account";
import { EvidencePanel } from "../components/EvidencePanel";
import { ExplanationPanel } from "../components/ExplanationPanel";
import { SkillGapPanel } from "../components/SkillGapPanel";
import { SourceNote } from "../components/SourceNote";
import { GraphReasons, notices } from "./GraphResultsPage";

type Matches = Pick<GraphPreview, "source" | "input_notices"> & {
  strategy: "profile" | "hybrid";
  generation: string;
  supported: number;
  candidates: number;
  catalogue_size: number;
  profile_percent: number;
  suggestions: (GraphPreview["suggestions"][number] & {
    profile_points: number;
    profile_rank: number;
    rating: number | null;
    interest_rank: number | null;
    fusion_index: number | null;
  })[];
};

export function Guidance({
  profile,
  answers,
}: {
  profile: StudentProfile;
  answers: number[];
}) {
  const { session } = useContext(AccountContext);
  const complete = answers.length === 60 && answers.every(Boolean);
  const [combined, setCombined] = useState(complete);
  const [attempt, retry] = useState(0);
  const [result, setResult] = useState<Matches>();
  const [error, setError] = useState("");
  const academic = combined ? answers : undefined;
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch(BASE + "/recommendations/guidance", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ profile, answers: academic }),
          signal: AbortSignal.any([
            controller.signal,
            AbortSignal.timeout(120000),
          ]),
          credentials: "omit",
          cache: "no-store",
          redirect: "error",
        });
        const data = await response.json();
        if (!response.ok)
          throw Error(
            typeof data?.detail === "string"
              ? data.detail
              : "Profile matching unavailable. Check your profile and local catalogue.",
          );
        if (
          data.strategy !== (academic ? "hybrid" : "profile") ||
          data.persisted !== false ||
          !Array.isArray(data.suggestions) ||
          data.suggestions.some(
            (r: Matches["suggestions"][number]) =>
              !r.reasons.length ||
              !Number.isFinite(r.profile_points) ||
              (academic ? !Number.isFinite(r.rating) : r.rating !== null),
          )
        )
          throw Error("Unexpected recommendation response.");
        if (!controller.signal.aborted) setResult(data);
      } catch (e) {
        if (!controller.signal.aborted)
          setError(
            e instanceof Error && e.name === "Error"
              ? e.message
              : "Couldn’t reach profile matching. Check your local server and retry.",
          );
      }
    }
    void load();
    return () => controller.abort();
  }, [profile, academic, attempt]);
  function change(next: boolean) {
    setResult(undefined);
    setError("");
    setCombined(next);
    retry((n) => n + 1);
  }
  return (
    <section className="career-page guidance">
      <span className="eyebrow">CAREER EXPLORATION · O*NET</span>
      <h1>Historical profile comparison</h1>
      <p className="intro">
        Explore occupations linked to your reported skills, interests,
        activities and study areas. These matches do not determine suitability,
        entry requirements or employment chances.
      </p>
      <div className="preview-actions">
        {complete && (
          <button
            type="button"
            className="button primary"
            onClick={() => change(!combined)}
          >
            {combined
              ? "See wider profile matches"
              : "Include academic interest"}
          </button>
        )}
        <a className="button" href="#profile">
          Edit profile and optional answers
        </a>
        <a className="button" href="#career">
          Browse all careers
        </a>
      </div>
      {error ? (
        <div role="alert" className="error-panel">
          {error}{" "}
          <button className="button" onClick={() => change(combined)}>
            Try again
          </button>
        </div>
      ) : !result ? (
        <p role="status">
          Checking your profile against occupational evidence…
        </p>
      ) : (
        <>
          <div className="learned-policy">
            <strong>
              {combined
                ? "Profile + academic interest · limited to 48 mapped occupations"
                : "Profile matches · " +
                  result.catalogue_size.toLocaleString("en-US") +
                  " occupations searched"}
            </strong>
            <p role="status">
              Showing {result.suggestions.length} of {result.candidates}{" "}
              supported matches.{" "}
              {combined
                ? `Both lists are ranked again on this same set. Profile rank contributes ${result.profile_percent}% and predicted interest rank ${100 - result.profile_percent}%. ${result.supported} profile matches in the wider catalogue.`
                : "Only supported profile evidence counts. Academic answers are optional and unused in this view."}
            </p>
            {!session?.storage && (
              <p>
                <a href="#dashboard">
                  {session ? "Enable storage" : "Sign in"}
                </a>{" "}
                to save recommendations and bookmarks.
              </p>
            )}
            <details>
              <summary>
                How the order works and where the facts come from
              </summary>
              <p>
                Profile points add the strongest distinct matches, weighted by
                the occupational rating on its own scale. Skills require an
                exact reported match. A subject indicates exposure only.
                Qualifications, certifications and project notes earn no points.
              </p>
              {combined && (
                <p>
                  The frozen GCN–GMF predicts interest from six academic means
                  alone. Tied positions share their average. We combine
                  normalized positions with exploratory weights. This index is
                  not a probability.
                </p>
              )}
              <SourceNote source={result.source} />
            </details>
          </div>
          {result.input_notices.length > 0 && (
            <details className="career-group">
              <summary>
                Inputs excluded from scoring ({result.input_notices.length})
              </summary>
              <ul>
                {result.input_notices.map((n, i) => (
                  <li key={i}>
                    {n.input_text} · {notices[n.reason] ?? n.reason}
                  </li>
                ))}
              </ul>
            </details>
          )}
          {!result.candidates && (
            <p className="career-state">
              {combined && result.supported
                ? "No supported careers overlap the academic panel. Choose wider profile matches."
                : "No specific matches yet. Add a confirmed skill such as Programming, a subject or a more specific interest. No generic careers were substituted."}
            </p>
          )}
          <ol className="career-results preview-results">
            {result.suggestions.map((item) => {
              const code = item.occupation.occupation_id;
              const context = {
                strategy: result.strategy,
                generation: result.generation,
                profile,
                answers: academic,
              };
              return (
                <li key={code} data-code={code}>
                  <span className="small-muted">
                    Rank {item.rank} · O*NET {code}
                  </span>
                  <h2>
                    <a href={"#career/" + code + "?from=results"}>
                      {item.occupation.title}
                    </a>
                  </h2>
                  <p>{item.occupation.description}</p>
                  <div className="learned-metrics">
                    <div>
                      <strong>
                        Profile evidence · rank {item.profile_rank}
                      </strong>
                      <span>{item.profile_points.toFixed(3)} points</span>
                    </div>
                    {item.rating !== null && (
                      <div>
                        <strong>
                          Predicted academic interest · rank{" "}
                          {item.interest_rank}
                        </strong>
                        <span>{item.rating.toFixed(2)} / 5</span>
                      </div>
                    )}
                  </div>
                  {item.fusion_index !== null && (
                    <p>Combined rank index · {item.fusion_index.toFixed(4)}</p>
                  )}
                  <h3>What matched your profile</h3>
                  <GraphReasons reasons={item.reasons.slice(0, 3)} />
                  {item.reasons.length > 3 && (
                    <details>
                      <summary>
                        Show {item.reasons.length - 3} more matches
                      </summary>
                      <GraphReasons reasons={item.reasons.slice(3)} />
                    </details>
                  )}
                  <EvidencePanel occupationId={code} />
                  <ExplanationPanel {...context} occupationId={code} />
                  <SkillGapPanel
                    showBookmark={!!session?.storage}
                    occupationId={code}
                    generation={result.generation}
                    skills={profile.skills}
                  />
                  {session?.storage && (
                    <Save
                      path="recommendation"
                      label="Save recommendation"
                      body={{ ...context, occupation_id: code }}
                    />
                  )}
                </li>
              );
            })}
          </ol>
        </>
      )}
    </section>
  );
}
