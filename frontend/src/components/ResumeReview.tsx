import { useEffect, useRef, useState } from "react";
import {
  additions,
  chosenSkill,
  reviewResume,
  sections,
  type Additions,
  type Row,
} from "../api/resumes";

export function ResumeReview({
  merge,
  disabled,
}: {
  merge: (changes: Additions) => void;
  disabled: boolean;
}) {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const active = useRef<AbortController | null>(null);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => () => active.current?.abort(), []);
  function reset() {
    active.current?.abort();
    active.current = null;
    if (input.current) input.current.value = "";
    setFile(null);
    setRows(null);
    setBusy(false);
    setConsent(false);
    setError("");
    setNotice("");
  }
  async function review() {
    if (!file || !consent || busy) return;
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    setError("");
    setConsent(false);
    setFile(null);
    if (input.current) input.current.value = "";
    try {
      const result = await reviewResume(file, controller.signal);
      if (!controller.signal.aborted) setRows(result);
    } catch (issue) {
      if (!controller.signal.aborted)
        setError(
          issue instanceof Error &&
            !(issue instanceof TypeError) &&
            !(issue instanceof DOMException)
            ? issue.message
            : "Review interrupted. Retry or enter details manually.",
        );
    } finally {
      if (active.current === controller) setBusy(false);
    }
  }
  function change(index: number, patch: Partial<Row>) {
    setRows(
      (current) =>
        current?.map((row, i) => (i === index ? { ...row, ...patch } : row)) ??
        null,
    );
    setError("");
  }
  function apply() {
    if (!rows || disabled) return;
    try {
      merge(additions(rows));
      reset();
      setNotice(
        "Selected entries added to the form. Check them below and validate your profile. Nothing was saved.",
      );
    } catch (issue) {
      setError(
        issue instanceof Error ? issue.message : "Review your selections.",
      );
    }
  }
  const count = rows?.filter((row) => row.include).length ?? 0;
  return (
    <details className="form-card resume-review">
      <summary>
        Start with a résumé <span>Optional · PDF or DOCX</span>
      </summary>
      <div className="resume-body">
        <p>
          Use a text-based document up to 2 MiB. Remove contact details first.
          The local backend reads the file in memory without sending it to
          Gemini or saving a copy.
        </p>
        {!rows && !busy && (
          <>
            <label>
              Choose résumé
              <input
                ref={input}
                type="file"
                accept=".pdf,.docx"
                onChange={(e) => {
                  setFile(e.target.files?.[0] ?? null);
                  setConsent(false);
                  setError("");
                  setNotice("");
                }}
              />
            </label>
            <label className="resume-check">
              <input
                type="checkbox"
                checked={consent}
                disabled={!file}
                onChange={(e) => setConsent(e.target.checked)}
              />
              I agree to local processing for this review.
            </label>
            <button
              type="button"
              className="button primary"
              disabled={!file || !consent}
              onClick={review}
            >
              Review résumé
            </button>
          </>
        )}
        {busy && <p role="status">Reading text and matching skills locally…</p>}
        {rows &&
          (rows.length ? (
            <>
              <h3>Check each suggestion</h3>
              <p>
                Matches can be incomplete or incorrect. Check each skill only if
                you have it. These are self-reports, never independent
                verification. Remove personal details before adding entries.
                Leaving this page discards unmerged suggestions.
              </p>
              <p className="field-help">
                Skill vocabulary adapted from the{" "}
                <a
                  href="https://www.onetcenter.org/database.html"
                  target="_blank"
                  rel="noreferrer"
                >
                  O*NET 31.0 Database
                </a>{" "}
                (USDOL/ETA, CC BY 4.0).
              </p>
              {(["skills", ...sections] as const).map(
                (field) =>
                  rows.some((row) => row.field === field) && (
                    <section key={field}>
                      <h4>
                        {field === "skills"
                          ? "Skills · O*NET"
                          : field[0].toUpperCase() + field.slice(1)}
                      </h4>
                      {rows.map((row, i) => {
                        if (row.field !== field) return null;
                        const chosen = chosenSkill(row);
                        return (
                          <div className="resume-entry" key={i}>
                            <div>
                              {row.choices ? (
                                <>
                                  <label>
                                    “{row.text}” · line {row.line} ·{" "}
                                    {row.match === "exact"
                                      ? "exact"
                                      : row.match === "ambiguous"
                                        ? "ambiguous"
                                        : "approximate"}
                                    <select
                                      value={row.selected}
                                      onChange={(e) =>
                                        change(i, {
                                          selected: e.target.value,
                                          include: false,
                                        })
                                      }
                                    >
                                      <option value="">Choose a skill</option>
                                      {row.choices.map((choice) => (
                                        <option
                                          key={choice.element_id}
                                          value={choice.element_id}
                                        >
                                          {choice.name} · {choice.element_id}
                                        </option>
                                      ))}
                                      <optgroup label="Correct with a different O*NET skill">
                                        {row.alternatives?.map((choice) => (
                                          <option
                                            key={choice.element_id}
                                            value={choice.element_id}
                                          >
                                            {choice.name} · {choice.element_id}
                                          </option>
                                        ))}
                                      </optgroup>
                                    </select>
                                  </label>
                                  {chosen?.description && (
                                    <p className="field-help">
                                      {chosen.description}
                                    </p>
                                  )}
                                </>
                              ) : (
                                <label>
                                  Edit {field} · line {row.line}
                                  <input
                                    value={row.text}
                                    maxLength={120}
                                    onChange={(e) =>
                                      change(i, { text: e.target.value })
                                    }
                                  />
                                </label>
                              )}
                            </div>
                            <label className="resume-check">
                              <input
                                type="checkbox"
                                checked={row.include}
                                disabled={!!row.choices && !chosen}
                                onChange={(e) =>
                                  change(i, { include: e.target.checked })
                                }
                              />
                              {row.choices ? "I have this skill" : "Include"}
                            </label>
                          </div>
                        );
                      })}
                    </section>
                  ),
              )}
              <button
                className="button primary"
                type="button"
                disabled={!count || disabled}
                onClick={apply}
              >
                Add selected ({count})
              </button>
            </>
          ) : (
            <p role="status">
              No supported entries found. Try standard headings such as Skills,
              Education, Projects and Certifications, or enter details manually.
            </p>
          ))}
        {(busy || file || rows) && (
          <button type="button" className="text-button" onClick={reset}>
            {busy ? "Cancel review" : "Discard résumé"}
          </button>
        )}
        {error && (
          <p role="alert" className="error-panel">
            {error}
          </p>
        )}
        {notice && <p role="status">{notice}</p>}
      </div>
    </details>
  );
}
