import { Preparation } from "../components/Preparation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  compareSkills,
  technicalStatus,
  type Analysis,
} from "../api/skillGaps";
import { createPlan, type Roadmap } from "../api/roadmap";
import type { StudentSkill } from "../api/types";
import { Save } from "../components/Account";
import { SourceNote } from "../components/SourceNote";

function cost(value: number | null) {
  return value === null
    ? "Cost unknown"
    : value === 0
      ? "Free learning"
      : "₹" + value;
}
export function Results({
  plan,
  historical = false,
}: {
  plan: Roadmap;
  historical?: boolean;
}) {
  const stepNumber = (id: string) =>
    plan.steps.findIndex((s) => s.resource.id === id) + 1;
  return (
    <section className="plan-output" aria-live="polite">
      <h2>Your roadmap</h2>
      <p>{plan.message}</p>
      {plan.objectives.length > 0 && (
        <>
          <h3>Selected learning objectives</h3>
          <ol>
            {plan.objectives.map(({ skill, basis, issue, resource_id }) => (
              <li key={skill.element_id}>
                <strong>{skill.name}</strong> ·{" "}
                {basis === "reported_need"
                  ? "Reported learning need"
                  : "Personal goal"}{" "}
                · {resource_id ? "Step " + stepNumber(resource_id) : issue}
                <div className="small-muted">
                  O*NET · {skill.evidence.source_file}, row{" "}
                  {skill.evidence.source_row} ·{" "}
                  {"importance" in skill.evidence ? (
                    <>
                      {skill.element_id} · IM {skill.evidence.importance}/5 ·{" "}
                      {skill.evidence.date}
                    </>
                  ) : (
                    <>Software example · {skill.evidence.category}</>
                  )}
                </div>
              </li>
            ))}
          </ol>
        </>
      )}
      {plan.steps.length > 0 && (
        <>
          <div className="plan-summary">
            <strong>
              {plan.total_hours === null
                ? "Total time unknown"
                : plan.total_hours + " estimated hours"}{" "}
              · {cost(plan.total_cost_inr)}
            </strong>
            <p>
              {plan.timing === "within_target"
                ? "Estimated study time fits your target."
                : plan.timing === "over_target"
                  ? "This exceeds your target. Try fewer objectives or more weeks."
                  : "Target fit unknown. It requires weekly hours, target weeks and published durations."}
            </p>
            <small>
              Estimates cover listed learning materials only. Allow extra time
              for practice. Exams, certificates and supplies are separate.
            </small>
          </div>
          {plan.steps.map(({ resource: r, end_week, prerequisite_for }, i) => (
            <article className="career-group" key={r.id}>
              <div className="eyebrow">
                Step {i + 1}
                {end_week !== null ? " · By week " + end_week : ""}
                {prerequisite_for.length > 0
                  ? " · Preparation for step " +
                    prerequisite_for.map(stepNumber).join(", ")
                  : ""}
              </div>
              <h3>
                {historical ? (
                  r.title
                ) : (
                  <a href={r.url} target="_blank" rel="noreferrer">
                    {r.title} ↗
                  </a>
                )}
              </h3>
              <p>
                {r.provider} · {r.kind} · {r.difficulty ?? "Level unknown"} ·{" "}
                {r.hours === null ? "Duration unknown" : r.hours + " hours"}
              </p>
              <p>
                <strong>Before you start</strong> ·{" "}
                {r.prerequisites ??
                  "Prerequisites unknown. Check with the provider."}
              </p>
              <p>
                <strong>Practice</strong> · {r.activity}
              </p>
              <p className="milestone">
                <strong>Milestone</strong> · {r.milestone}
              </p>
              <p className="small-muted">
                {cost(r.cost_inr)} · {r.access} Certificate status —{" "}
                {r.certification.replace("_", " ")}. Link checked{" "}
                {r.verified_at.slice(0, 10)}.
              </p>
            </article>
          ))}
        </>
      )}
    </section>
  );
}

function Planner({ data, skills }: { data: Analysis; skills: StudentSkill[] }) {
  const [result, setResult] = useState<Roadmap | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const form = new FormData(e.currentTarget);
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const plan = await createPlan(data, skills, form, controller.signal);
      if (!controller.signal.aborted) setResult(plan);
    } catch (err) {
      if (!controller.signal.aborted)
        setError(err instanceof Error ? err.message : "Could not load a plan.");
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }
  return (
    <>
      <h1>{data.title}</h1>
      <a href={"#career/" + data.occupation_id}>
        View career and skill evidence
      </a>
        <Preparation key={data.occupation_id} code={data.occupation_id}/>
      {data.status === "insufficient_evidence" && !data.technical.length ? (
        <p>
          No usable skill ratings are available.{" "}
          <a href="#career">Choose another career</a>.
        </p>
      ) : (
        <form
          onSubmit={submit}
          onChange={() => {
            setResult(null);
            setError("");
          }}
        >
          <fieldset disabled={busy} className="career-group">
            <legend>Choose your objectives</legend>
            <p>
              We preselect only skills you reported lacking with O*NET
              importance of at least 3/5. Add any other skill as a personal
              goal. Unknown skills remain unknown.
            </p>
            <p className="field-help">
              General skills are ordered by occupational importance. Resource
              coverage varies. Your choices stay in this tab and go only to the
              project backend.
            </p>
            <div className="plan-goals">
              {data.comparisons.map((row) => (
                <label key={row.element_id}>
                  <input
                    type="checkbox"
                    name="objective"
                    defaultChecked={data.learning_need_ids.includes(
                      row.element_id,
                    )}
                    value={row.element_id}
                  />
                  <span>
                    {row.name}
                    <small>
                      {row.status === "unknown"
                        ? "Unknown"
                        : row.status === "has_skill"
                          ? "Reported present"
                          : "Reported absent"}{" "}
                      · {row.evidence.importance}/5
                    </small>
                  </span>
                </label>
              ))}
            </div>
            {data.technical.length > 0 && (
              <details className="technical-goals">
                <summary>
                  Software practice goals ({data.technical.length})
                </summary>
                <p>
                  Optional workplace examples without importance ratings. Select
                  only the tools you want to practise. Some tools have no
                  reviewed resource.
                </p>
                <div className="plan-goals">
                  {data.technical.map((row) => (
                    <label key={row.element_id}>
                      <input
                        type="checkbox"
                        name="objective"
                        value={row.element_id}
                      />
                      <span>
                        {row.name}
                        <small>
                          {technicalStatus(row)} · {row.evidence.category}
                        </small>
                      </span>
                    </label>
                  ))}
                </div>
              </details>
            )}
          </fieldset>
          <fieldset disabled={busy} className="career-group plan-options">
            <legend>Learning preferences · optional</legend>
            <label>
              Hours per week
              <input
                type="number"
                name="weekly"
                min="0.25"
                max="168"
                step="0.25"
              />
            </label>
            <label>
              Target weeks
              <input type="number" name="weeks" min="1" max="520" />
            </label>
            <label>
              Budget in ₹ (0 for free)
              <input type="number" name="budget" min="0" max="10000000" />
            </label>
            <label>
              Preferred format
              <select name="format">
                <option value="">Any format</option>
                <option value="course">Course</option>
                <option value="guide">Guide</option>
                <option value="documentation">Documentation</option>
              </select>
            </label>
          </fieldset>
          <button className="button primary" type="submit" disabled={busy}>
            {busy ? "Building…" : "Create my roadmap"}
          </button>
        </form>
      )}
      {busy && <p role="status">Checking resources and prerequisites…</p>}
      {error && (
        <p className="error-panel" role="alert">
          {error}
        </p>
      )}
      {result && (
        <>
          <Results plan={result} />
          {result.steps.length > 0 && (
            <Save
              path="roadmap"
              label="Save roadmap"
              body={{
                inputs: result.inputs,
                plan: { ...result, inputs: undefined },
              }}
            />
          )}
        </>
      )}
      <SourceNote source={data.source} />
    </>
  );
}

export function LearningPlanPage({
  code,
  skills,
}: {
  code?: string;
  skills: StudentSkill[];
}) {
  const [data, setData] = useState<Analysis | null>(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!code) return;
    const controller = new AbortController();
    setData(null);
    setError("");
    compareSkills(code, undefined, skills, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setData(result);
      })
      .catch((err) => {
        if (!controller.signal.aborted)
          setError(
            err instanceof Error ? err.message : "Unable to load skills.",
          );
      });
    return () => controller.abort();
  }, [code, skills, attempt]);
  return (
    <section className="career-page learning-page">
      <span className="eyebrow">Learning plan</span>
      {!code ? (
        <>
          <h1>Choose a career to start</h1>
          <p>
            Open a career and select “Build a learning plan” to choose skills,
            set your study time and find verified resources.
          </p>
          <div className="preview-actions">
            <a className="button primary" href="#career">
              Browse careers
            </a>
            <a className="button" href="#results">
              Career exploration
            </a>
          </div>
        </>
      ) : error ? (
        <p role="alert">
          {error}{" "}
          <button
            type="button"
            className="button"
            onClick={() => setAttempt((n) => n + 1)}
          >
            Try again
          </button>{" "}
          <a href="#career">Browse careers</a>
        </p>
      ) : data ? (
        <Planner data={data} skills={skills} />
      ) : (
        <p role="status">Loading occupational skills…</p>
      )}
    </section>
  );
}
