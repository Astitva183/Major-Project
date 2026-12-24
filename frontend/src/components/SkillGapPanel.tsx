import { Preparation } from "../components/Preparation";
import { useEffect, useState } from "react";
import {
  compareSkills,
  technicalStatus,
  type Analysis,
  type Comparison,
} from "../api/skillGaps";
import type { StudentSkill } from "../api/types";
import { Save } from "./Account";
import { SourceNote } from "./SourceNote";

function SkillGroup({
  title,
  rows,
  expanded = false,
}: {
  title: string;
  rows: Comparison[];
  expanded?: boolean;
}) {
  if (!rows.length) return null;
  return (
    <details className="skill-group" open={expanded}>
      <summary>
        {title} ({rows.length})
      </summary>
      {rows.map(
        ({ element_id, name, description, basis, status, evidence }) => (
          <details key={element_id} className="skill-evidence">
            <summary>
              {name}{" "}
              <span>Importance {evidence.importance.toFixed(2)} / 5</span>
            </summary>
            {description && <p>{description}</p>}
            {status === "unknown" && (
              <p>
                {basis === "unreported"
                  ? "No matching report."
                  : basis === "conflicting_reports"
                    ? "Your answers conflict. Review this skill."
                    : "You marked this skill as unknown."}
              </p>
            )}
            <p className="small-muted">
              O*NET · {evidence.source_file}, row {evidence.source_row} ·{" "}
              {element_id} · {evidence.scale_id} · {evidence.date}
            </p>
          </details>
        ),
      )}
    </details>
  );
}

function ComparisonResults({ data }: { data: Analysis }) {
  const needs = new Set(data.learning_need_ids);
  const absent = data.comparisons.filter(
    (row) =>
      row.status === "does_not_have_skill" && row.basis === "self_reported",
  );
  const priorities = absent.filter((row) => needs.has(row.element_id));
  return (
    <div aria-live="polite">
      {data.status === "insufficient_evidence" ? (
        <p>
          No usable skill importance ratings were available for this career. No
          rated comparison can be made.
        </p>
      ) : (
        <>
          <dl className="comparison-counts">
            <div>
              <dt>Reported present</dt>
              <dd>
                {
                  data.comparisons.filter((row) => row.status === "has_skill")
                    .length
                }
              </dd>
            </div>
            <div>
              <dt>Reported absent</dt>
              <dd>{absent.length}</dd>
            </div>
            <div>
              <dt>Unknown</dt>
              <dd>
                {
                  data.comparisons.filter((row) => row.status === "unknown")
                    .length
                }
              </dd>
            </div>
          </dl>
          <p>
            O*NET rates how important each skill is for the occupation. Your
            answers are self-reported. Open a skill to check its source.
          </p>
          <p>
            Possible learning needs include skills you said you lack with
            importance of at least 3 out of 5, highest first.
          </p>
          {priorities.length === 0 && (
            <p>
              No reported absences meet this threshold. This does not establish
              readiness.
            </p>
          )}
          <SkillGroup
            title="Possible learning needs"
            rows={priorities}
            expanded
          />
          <SkillGroup
            title="Other skills you said you lack"
            rows={absent.filter((row) => !needs.has(row.element_id))}
          />
          <SkillGroup
            title="Skills you reported having"
            rows={data.comparisons.filter((row) => row.status === "has_skill")}
            expanded
          />
          <SkillGroup
            title="Unknown or unreported"
            rows={data.comparisons.filter((row) => row.status === "unknown")}
          />
          <p className="field-help">
            Unknown skills stay out of learning priorities. No skill gap has
            been independently confirmed.
          </p>
        </>
      )}
      {data.technical.length > 0 && (
        <details className="skill-group technical">
          <summary>Software examples ({data.technical.length})</summary>
          <p>
            O*NET records these tools in this occupation without importance
            ratings. They are examples, not job requirements. Choose any you
            want to practise in your roadmap.
          </p>
          <ul>
            {data.technical.map((row) => (
              <li key={row.element_id}>
                <strong>{row.name}</strong> · {technicalStatus(row)}{" "}
                {row.sources.includes("resume_self_reported")
                  ? "· résumé self-report"
                  : ""}
                <p className="small-muted">
                  {row.evidence.category} · {row.evidence.source_file}, row{" "}
                  {row.evidence.source_row}
                </p>
              </li>
            ))}
          </ul>
        </details>
      )}
      {data.unresolved.length > 0 && (
        <>
          <h4>Check these names</h4>
          <p>
            Use a unique exact name or confirm a matching concept. Review these
            entries in your profile.
          </p>
          <ul>
            {data.unresolved.map((row) => (
              <li key={row.input}>
                {row.input} —{" "}
                {row.status === "ambiguous"
                  ? "ambiguous name"
                  : row.status === "candidates"
                    ? "possible matches"
                    : "no match"}{" "}
                {row.candidates
                  .map((c) => c.name + " (" + c.element_id + ")")
                  .join(", ")}
              </li>
            ))}
          </ul>
        </>
      )}
      {data.outside_evidence.length > 0 && (
        <p>
          No usable importance rating for {data.outside_evidence.join(", ")} in
          this occupation.
        </p>
      )}
      <a href="#profile">Review your skills</a> ·{" "}
      <a href={"#learning-plan/" + data.occupation_id}>
        Choose learning objectives
      </a>
      <SourceNote source={data.source} />
    </div>
  );
}

export function SkillGapPanel({
  occupationId,
  generation,
  skills,
  showBookmark = true,
}: {
  showBookmark?: boolean;
  occupationId: string;
  generation: string;
  skills: StudentSkill[];
}) {
  const [data, setData] = useState<Analysis | null>(null);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    setError("");
    setData(null);
    if (!open) return;
    const controller = new AbortController();
    compareSkills(occupationId, generation, skills, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setData(result);
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted)
          setError(
            error instanceof Error
              ? error.message
              : "Skill comparison unavailable.",
          );
      });
    return () => controller.abort();
  }, [open, occupationId, generation, skills, attempt]);
  return (
    <>
      <details
        className="career-group skill-panel"
        onToggle={(event) => {
          if (event.target === event.currentTarget)
            setOpen(event.currentTarget.open);
        }}
      >
        <summary>
          Compare skills
          <span>
            See possible learning needs and occupational evidence. No Gemini
            call.
          </span>
        </summary>
        {!skills.length && (
          <p>
            No validated skill reports yet.{" "}
            <a href="#profile">Add skills and validate your profile</a> to
            personalize this comparison.
          </p>
        )}
        {open && !data && !error && (
          <p role="status">Checking occupational skill ratings…</p>
        )}
        {error && (
          <p role="alert">
            {error}{" "}
            <button
              className="button"
              type="button"
              onClick={() => setAttempt((value) => value + 1)}
            >
              Try again
            </button>
          </p>
        )}
        <Preparation key={occupationId} code={occupationId}/>
        {data && <ComparisonResults data={data} />}
      </details>
      <a className="button plan-link" href={"#learning-plan/" + occupationId}>
        Build a learning plan
      </a>
      {showBookmark && (
        <Save
          path="bookmark"
          label="Bookmark career"
          body={{ occupation_id: occupationId }}
        />
      )}
    </>
  );
}
