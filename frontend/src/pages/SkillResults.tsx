import { ScoreInspection } from "../components/ScoreInspection";
import { useContext, useEffect, useState } from "react";
import { BASE, JSON_POST } from "../api/base";
import type { StudentProfile } from "../api/types";
import type { CareerSummary, OccupationSource } from "../api/careerTypes";
import { AccountContext, Save } from "../components/Account";
import { SkillGapPanel } from "../components/SkillGapPanel";
import { EvidencePanel } from "../components/EvidencePanel";
import { ExplanationPanel } from "../components/ExplanationPanel";
import { SourceNote } from "../components/SourceNote";

type GraphReason = {
  input_field: string;
  node_uid: string;
  node_name: string;
  source_file: string;
  source_row: number;
};

type Result = {
  strategy: "skills_joint";
  generation: string;
  source: OccupationSource;
  encoded: string[];
  context_used: string[];
  excluded: string[];
  candidates: number;
  suggestions: {
    rank: number;
    occupation: CareerSummary;
    score: number;
    reasons: GraphReason[];
    context_points: number;
  }[];
};

export function SkillResults({ profile }: { profile: StudentProfile | null }) {
  if (!profile)
    return (
      <section className="career-page">
        <h1>Start with your profile</h1>
        <p>Tell us which skills you have to see careers worth exploring.</p>
        <div className="preview-actions">
          <a className="button primary" href="#profile">
            Add my skills
          </a>
          <a className="button" href="#career">
            Browse careers
          </a>
        </div>
      </section>
    );
  return <Matches profile={profile} />;
}

function Matches({ profile }: { profile: StudentProfile }) {
  const { session } = useContext(AccountContext);
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch(BASE + "/recommendations/skills", {
          ...JSON_POST,
          body: JSON.stringify(profile),
          signal: AbortSignal.any([
            controller.signal,
            AbortSignal.timeout(90000),
          ]),
        });
        const data = await response.json();
        if (
          !response.ok ||
          data.strategy !== "skills_joint" ||
          data.persisted !== false
        )
          throw new Error();
        if (!controller.signal.aborted) setResult(data);
      } catch {
        if (!controller.signal.aborted)
          setError(
            "We couldn’t load your matches. Try again later or browse careers while you wait.",
          );
      }
    }
    void load();
    return () => controller.abort();
  }, [profile]);
  return (
    <section className="career-page preview-page skill-ranking">
      <span className="eyebrow">02 / MY MATCHES</span>
      <h1>Careers to explore</h1>
      <a href="#profile">Edit my skills</a>
      {error ? (
        <p role="alert">{error}</p>
      ) : !result ? (
        <p role="status">Looking for careers connected to your skills…</p>
      ) : (
        <>
          <div className="learned-policy">
            {result.encoded.length > 0 ? (
              <>
                <strong>
                  {result.suggestions.length} suggestions from{" "}
                  {result.candidates} occupations
                </strong>
                <p>Based on your recognized skills</p>
                <ul className="skill-tags">
                  {result.encoded.map((name) => (
                    <li key={name}>{name}</li>
                  ))}
                </ul>
                {!!result.context_used?.length && (
                  <p>Reviewed context · {result.context_used.join(" · ")}</p>
                )}
                <p>
                  Use these suggestions to explore. Scores don’t predict success
                  or eligibility.
                </p>
                {result.encoded.length < 6 && (
                  <p>
                    A short list gives us less information. Add more skills to
                    refine your matches.
                  </p>
                )}
              </>
            ) : (
              <p role="status">
                Confirm at least one recognized skill such as Programming,
                Writing or Python to rank careers. You can also{" "}
                <a href="#career">browse all careers</a>.
              </p>
            )}
            {result.excluded.length > 0 && (
              <p>
                Unconfirmed, conflicting or unmatched ·{" "}
                {result.excluded.join(", ")}
              </p>
            )}
            <details>
              <summary>
                How we rank careers and where the data comes from
              </summary>
              <p>
                CC-SK4 combines patterns learned by GCN and GMF with direct
                O*NET matches. Confirmed interests and activities can add up to
                eight points without excluding any occupation. The model was
                tested on constructed examples. Scores are relative, not
                percentages. Software examples are not requirements.
              </p>
              <SourceNote source={result.source} />
            </details>
          </div>
          <ol className="career-results preview-results">
            {result.suggestions.map(
              ({ rank, occupation, score, reasons, context_points }) => {
                const code = occupation.occupation_id;
                const overlaps = [
                  ...new Set(reasons.map((reason) => reason.node_name)),
                ];
                const context = {
                  profile,
                  generation: result.generation,
                  strategy: result.strategy,
                };
                return (
                  <li key={code} data-code={code} data-score={score}>
                    <span className="match-rank">#{rank}</span>
                    <h2>
                      <a href={"#career/" + code + "?from=results"}>
                        {occupation.title}
                      </a>
                    </h2>
                    <p>{occupation.description}</p>
                    {overlaps.length > 0 && (
                      <div className="match-overlap">
                        <strong>What connects you to this role</strong>
                        <ul className="skill-tags">
                          {overlaps.map((name) => (
                            <li key={name}>{name}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {!!result.context_used?.length && (
                      <p>
                        Context contribution · {context_points.toFixed(2)}{" "}
                        points.{" "}
                        {context_points === 0 &&
                          "No supporting context observation found."}
                      </p>
                    )}
                    {reasons.length ? (
                      <details>
                        <summary>
                          Check {reasons.length} direct source overlaps
                        </summary>
                        <ul>
                          {reasons.map((r) => (
                            <li key={r.node_uid + r.input_field}>
                              {r.input_field} · {r.node_name} · {r.source_file},
                              row {r.source_row}
                            </li>
                          ))}
                        </ul>
                      </details>
                    ) : (
                      <p>
                        No direct overlap. This suggestion relies on learned
                        patterns.
                      </p>
                    )}
                    <SkillGapPanel
                      showBookmark={!!session?.storage}
                      occupationId={code}
                      generation={result.generation}
                      skills={profile.skills}
                    />
                    <p className="small-muted">
                      O*NET {code} · Relative score {score.toFixed(3)}
                    </p>
                    <ScoreInspection
                      key={score}
                      profile={profile}
                      code={code}
                      score={score}
                    />
                    <EvidencePanel occupationId={code} />
                    <ExplanationPanel {...context} occupationId={code} />
                    {session?.storage && (
                      <Save
                        path="recommendation"
                        label="Save recommendation"
                        body={{ ...context, occupation_id: code }}
                      />
                    )}
                  </li>
                );
              },
            )}
          </ol>
        </>
      )}
    </section>
  );
}
