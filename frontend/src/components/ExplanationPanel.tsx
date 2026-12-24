import { useEffect, useRef, useState } from "react";
import {
  explain,
  type Explanation,
  type ExplanationInput,
} from "../api/explanations";
import { SourceNote } from "./SourceNote";

export function ExplanationPanel(input: ExplanationInput) {
  const [consent, setConsent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<Explanation | null>(null);
  const [error, setError] = useState("");
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  async function generate() {
    if (!consent || loading) return;
    const controller = new AbortController();
    active.current = controller;
    setConsent(false);
    setLoading(true);
    setError("");
    try {
      const response = await explain(input, consent, controller.signal);
      if (!controller.signal.aborted) setResult(response);
    } catch (err) {
      if (!controller.signal.aborted)
        setError(
          err instanceof TypeError
            ? "We couldn’t reach the explanation service."
            : err instanceof Error && err.name === "TimeoutError"
              ? "The explanation took too long. Please try later."
              : err instanceof Error
                ? err.message
                : "Explanation unavailable.",
        );
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }
  return (
    <details className="career-group evidence-panel">
      <summary>
        {input.answers || input.strategy === "skills_joint"
          ? "Explain occupational evidence"
          : "Why this career?"}{" "}
        · Optional Gemini explanation
      </summary>
      {!result && (
        <>
          <p>
            {(input.answers || input.strategy === "skills_joint") &&
              "Gemini selects supporting evidence. It cannot change the ranking or explain hidden factors and receives no questionnaire items, predictions or ranks. "}
            Our backend rechecks your profile locally. Google Gemini receives
            this career, public O*NET facts and which categories matched your
            profile. These can reveal your interests or skills. Your typed
            answers and skill declarations stay on the backend.
          </p>
          <p className="field-help">
            Google may retain or review requests under its{" "}
            <a
              href="https://ai.google.dev/gemini-api/terms"
              target="_blank"
              rel="noreferrer"
            >
              service terms
            </a>
            . Skipping this leaves your results unchanged.
          </p>
          <label className="explanation-consent">
            <input
              type="checkbox"
              disabled={loading}
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
            />
            I am 18 or older and agree to share these details with Google for
            this request.
          </label>
          <button
            type="button"
            className="button"
            disabled={!consent || loading}
            onClick={generate}
          >
            {loading
              ? "Generating…"
              : error
                ? "Try again"
                : "Explain this match"}
          </button>
        </>
      )}
      {loading && (
        <p role="status">Checking sources and generating your explanation…</p>
      )}
      {error && (
        <p role="alert" className="error-panel">
          {error} Your ranking is unchanged. Open “Explore source evidence” to
          read the local sources.
        </p>
      )}
      {result && (
        <div aria-live="polite">
          <h4>
            {input.answers
              ? "Occupational evidence · separate from the model score"
              : "Why this appeared"}
          </h4>
          <p className="field-help">
            Gemini selected source matches. The backend checked citations and
            added available preparation and skill information locally. This does not
            establish suitability.
          </p>
          {result.claims.map(({ kind, text, citation }, i) => (
            <div key={i} className="evidence-passage">
              {kind !== "reason" && result.claims[i - 1]?.kind === "reason" && (
                <h4>Skills to reflect on · local comparison</h4>
              )}
              <p>{text}</p>
              <details>
                <summary>
                  Source [{i + 1}] · O*NET {citation.topic}
                </summary>
                <p>{citation.excerpt}</p>
                <ul>
                  {citation.references.map((ref, j) => (
                    <li key={j}>
                      {ref.source_file} · {ref.source_field}
                      {ref.source_row !== null && ` · row ${ref.source_row}`}
                    </li>
                  ))}
                </ul>
                <small className="evidence-id">{citation.evidence_id}</small>
              </details>
            </div>
          ))}
          <p>
            No skill gaps are independently confirmed. O*NET describes
            occupational skills without establishing entry requirements.
            Unreported skills remain unknown.
          </p>
          <SourceNote source={result.source} />
        </div>
      )}
    </details>
  );
}
