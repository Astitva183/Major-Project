import { useEffect, useState } from "react";
import {
  previewRecommendations,
  type MatchReason,
  type RecommendationPreview,
} from "../api/recommendations";
import type { StudentProfile } from "../api/types";
import { Save } from "../components/Account";
import { SkillGapPanel } from "../components/SkillGapPanel";
import { ExplanationPanel } from "../components/ExplanationPanel";
import { EvidencePanel } from "../components/EvidencePanel";
import { SourceNote } from "../components/SourceNote";
import { SkillResults } from "./SkillResults";
import { Guidance } from "./Guidance";
import { LearnedResults } from "./LearnedResults";
import { methods, PRIMARY, type Learned } from "../api/learned";
import { GraphResultsPage } from "./GraphResultsPage";
import type { GraphStrategy } from "../api/graphRecommendations";

const inputLabels = {
  interests: "Interest",
  preferred_activities: "Preferred activity",
  subjects: "Studied subject (exposure, not mastery)",
  skills: "Skill you say you have (self-reported)",
};
const noticeLabels: Record<string, string> = {
  broad_match:
    "Shared by more than half the catalogue; cannot start a useful preview on its own. It may still contribute alongside more specific input.",
  unknown_skill: "Not used in ranking: you have not said you have this skill.",
  reported_absence:
    "Not used in ranking: saying you lack a skill does not exclude careers.",
  no_supported_match:
    "No supported match in the available source facts. Try another short topic or browse.",
  too_broad: "Too general to match. Try a specific topic or activity.",
  negated_or_ambiguous:
    "Negative or ambiguous wording was not treated as a positive preference.",
  duplicate_term: "Equivalent wording was counted once in this dimension.",
};

function Reasons({
  reasons,
  absence = false,
}: {
  reasons: MatchReason[];
  absence?: boolean;
}) {
  return (
    <ul className="match-reasons">
      {reasons.map((reason, index) => (
        <li key={`${reason.input_field}-${index}`}>
          <p>
            <strong>
              {absence
                ? "Skill you say you do not have (self-reported)"
                : inputLabels[reason.input_field]}
              : “{reason.input_text}”
            </strong>
          </p>
          <p>
            Matched source fact: “
            {reason.fact_text.length > 180
              ? `${reason.fact_text.slice(0, 180)}…`
              : reason.fact_text}
            ”
          </p>
          <details>
            <summary>Check this match</summary>
            <p>Full source fact: “{reason.fact_text}”</p>
            <p>
              {reason.match_method === "explicit_alias"
                ? "Explicit wording alternative"
                : "Word match"}
              : “{reason.matched_term}”. Matched terms:{" "}
              {reason.matched_tokens.join(", ")}.
            </p>
            <p>
              Occupation {reason.occupation_id} · {reason.source_field} ·{" "}
              {reason.source_file}
              {reason.source_row === null ? "" : `, row ${reason.source_row}`}.
            </p>
            {reason.element_id ? (
              <p>
                Element {reason.element_id}; observed {reason.date}; source
                scale {reason.scale_id}: {reason.value}.
              </p>
            ) : null}
          </details>
        </li>
      ))}
    </ul>
  );
}

function LexicalResultsPage({ profile }: { profile: StudentProfile }) {
  const [loaded, setLoaded] = useState<{
    profile: StudentProfile;
    data?: RecommendationPreview;
    error?: string;
  } | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    previewRecommendations(profile, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setLoaded({ profile, data });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted)
          setLoaded({
            profile,
            error:
              error instanceof Error
                ? error.message
                : "Career exploration is unavailable.",
          });
      });
    return () => controller.abort();
  }, [profile, attempt]);
  const current = loaded?.profile === profile ? loaded : null;
  const data = current?.data;
  return (
    <section
      className="career-page preview-page"
      aria-labelledby="preview-title"
      aria-busy={!current}
    >
      <header className="page-intro">
        <span className="eyebrow">AN INITIAL EXPLORATION</span>
        <h1 id="preview-title">Career possibilities to explore</h1>
        <p className="intro">
          Based on your responses and sourced occupation information. This is an
          initial text-matching baseline, not validated suitability or a
          prediction of success.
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
        Exploration does not save your profile. Interests and activities guide
        the ordering; studied subjects and skills you say you have break ties.
        Unanswered skills do not establish gaps. Qualifications and Indian
        eligibility have not been assessed.
      </p>
      <p className="field-help">
        Words can have different meanings. Check each matched fact and try a
        more specific topic if a result seems unrelated. Some careers require
        further study or licensing that this preview does not check.
      </p>
      {!current ? (
        <p role="status">Exploring source-backed career matches…</p>
      ) : null}
      {current?.error ? (
        <div role="alert" className="error-panel">
          <h2>Career exploration unavailable</h2>
          <p>{current.error}</p>
          <button
            type="button"
            className="button primary"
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
          {data.source ? <SourceNote source={data.source} /> : null}
          {data.status === "insufficient_information" ? (
            <div className="career-state">
              <h2>A little more information would help</h2>
              <p>
                Try short topics such as “biology,” “illustration,” or “soil.”
                Skills are optional. {data.matched_occupation_count} occupations
                have supported matches; no generic list was substituted.
              </p>
            </div>
          ) : null}
          {data.input_notices.length ? (
            <details className="career-group">
              <summary>Inputs to review</summary>
              <ul>
                {data.input_notices.map((notice, index) => (
                  <li key={index}>
                    <strong>
                      {notice.input_field.replaceAll("_", " ")}: “
                      {notice.input_text}”
                    </strong>{" "}
                    — {noticeLabels[notice.reason] ?? notice.reason}
                  </li>
                ))}
              </ul>
            </details>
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
                {item.interest_alignment.length ? (
                  <Reasons reasons={item.interest_alignment} />
                ) : (
                  <p>
                    No interest/activity match. This suggestion is based on
                    reported preparation only.
                  </p>
                )}
                <h3>Existing preparation</h3>
                {item.existing_preparation.length ? (
                  <Reasons reasons={item.existing_preparation} />
                ) : (
                  <p>
                    No preparation match was found in the available source
                    facts. This does not mean you lack the skills or cannot
                    enter this career.
                  </p>
                )}
                {item.reported_absence_context.length ? (
                  <details>
                    <summary>
                      Skills you said you do not have — for reflection
                    </summary>
                    <p>
                      These matches did not lower your rank or exclude this
                      career. They are not entry requirements or an assessed
                      deficit.
                    </p>
                    <Reasons reasons={item.reported_absence_context} absence />
                  </details>
                ) : null}
                {data.generation && (
                  <>
                    <Save
                      path="recommendation"
                      label="Save recommendation"
                      body={{
                        profile,
                        occupation_id: item.occupation.occupation_id,
                        strategy: "lexical",
                        generation: data.generation,
                      }}
                    />
                    <SkillGapPanel
                      occupationId={item.occupation.occupation_id}
                      generation={data.generation}
                      skills={profile.skills}
                    />
                    <ExplanationPanel
                      profile={profile}
                      occupationId={item.occupation.occupation_id}
                      generation={data.generation}
                      strategy="lexical"
                    />
                  </>
                )}
                <EvidencePanel occupationId={item.occupation.occupation_id} />
              </li>
            ))}
          </ol>
          <p className="small-muted">
            Method: {data.method}. Education details, goals, work preferences
            and proficiency ratings are not used by this first baseline. Source
            ratings filter occupational facts; they do not rate you. One result
            per O*NET base occupation is shown to reduce repeated
            specializations.
          </p>
        </>
      ) : null}
    </section>
  );
}

export function ResultsPage({
  profile,
  answers,
}: {
  profile: StudentProfile | null;
  answers: number[];
}) {
  type Strategy = "historical" | "lexical" | GraphStrategy | Learned;
  const [comparison, setComparison] = useState<Strategy | null>(null);
  const strategy = comparison ?? PRIMARY;
  if (!profile)
    return (
      <section className="career-page">
        <h1>Start with your profile</h1>
        <p>Confirm your skills and validate your profile.</p>
        <div className="preview-actions">
          <a className="button primary" href="#profile">
            Your profile
          </a>
          <a className="button" href="#career">
            Browse careers
          </a>
        </div>
      </section>
    );
  return (
    <>
      <div
        className="career-page strategy-picker"
        data-expanded={comparison !== null}
      >
        <button
          className="button"
          aria-expanded={comparison !== null}
          onClick={() => setComparison(comparison === null ? PRIMARY : null)}
        >
          {comparison === null
            ? "Research comparisons"
            : "Return to career matches"}
        </button>
        {comparison !== null && (
          <>
            <label htmlFor="recommendation-strategy">
              <strong>Research comparison only</strong>
            </label>
            <select
              id="recommendation-strategy"
              value={strategy}
              onChange={(e) => setComparison(e.target.value as Strategy)}
            >
              <option value="lexical">Lexical matching (baseline)</option>
              <option value="graph">Graph matching</option>
              <option value="semantic_graph">
                Semantic graph matching (local model)
              </option>
              <option value="historical">
                Historical profile / academic blend
              </option>
              <optgroup label="Experimental · questionnaire required">
                {Object.entries(methods).map(([key, name]) => (
                  <option key={key} value={key}>
                    {name}
                  </option>
                ))}
              </optgroup>
            </select>
            <p className="field-help">
              The first three methods search the full catalogue. Experimental
              methods predict interest within 48 occupations. Questionnaire ·{" "}
              {answers.filter(Boolean).length}/60.
            </p>
          </>
        )}
      </div>
      {comparison === null ? (
        <SkillResults profile={profile} />
      ) : strategy === "historical" ? (
        <Guidance profile={profile} answers={answers} />
      ) : strategy === "lexical" ? (
        <LexicalResultsPage profile={profile} />
      ) : strategy === "graph" || strategy === "semantic_graph" ? (
        <GraphResultsPage
          key={strategy}
          profile={profile}
          strategy={strategy}
        />
      ) : (
        <LearnedResults
          key={strategy}
          profile={profile}
          answers={answers}
          strategy={strategy}
        />
      )}
    </>
  );
}
