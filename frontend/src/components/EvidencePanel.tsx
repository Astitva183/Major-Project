import { useEffect, useId, useRef, useState } from "react";
import { retrieveEvidence, type EvidenceResponse, type EvidenceTopic } from "../api/evidence";

export function EvidencePanel({ occupationId }: { occupationId: string }) {
  const id = useId();
  const [topic, setTopic] = useState<EvidenceTopic>("overview");
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<EvidenceResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  function reset() {
    active.current?.abort();
    setLoading(false);
    setResult(null);
    setError("");
  }
  async function lookup() {
    reset();
    const controller = new AbortController();
    active.current = controller;
    setLoading(true);
    try {
      const response = await retrieveEvidence(occupationId, topic, query, controller.signal);
      if (!controller.signal.aborted) setResult(response);
    } catch (err) {
      if (!controller.signal.aborted)
        setError(err instanceof Error ? err.message : "Evidence retrieval is unavailable.");
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }
  return (
    <details className="career-group evidence-panel">
      <summary>Explore source evidence</summary>
      <p className="field-help">Search local O*NET passages for this occupation. MiniLM and ChromaDB retrieve similar text. Evidence cannot change the ranking or establish entry requirements.</p>
      <div className="evidence-controls">
        <label htmlFor={`${id}-topic`}>Evidence topic</label>
        <select id={`${id}-topic`} value={topic} onChange={(e) => { reset(); setTopic(e.target.value as EvidenceTopic); }}>
          <option value="overview">Overview</option>
          <option value="skills">Skills</option>
          <option value="interests">Interests</option>
          <option value="software">Software</option>
          <option value="knowledge">Knowledge areas</option>
          <option value="tasks">Occupational tasks</option>
          <option value="detailed">Detailed activities</option>
          <option value="preparation">Typical preparation</option>
          <option value="activities">Work activities</option>
        </select>
        <label htmlFor={`${id}-query`}>Optional search terms (not personal data)</label>
        <input id={`${id}-query`} value={query} maxLength={120} onChange={(e) => { reset(); setQuery(e.target.value); }} placeholder="e.g. problem solving" />
        <button className="button" type="button" disabled={loading} onClick={lookup}>{loading ? "Retrieving…" : "Find evidence"}</button>
      </div>
      {loading && <p role="status">Retrieving local source passages…</p>}
      {error && <p role="alert" className="error-panel">{error}</p>}
      {result && (
        <div aria-live="polite">
          <p>{result.message}</p>
          {result.passages.map((passage, index) => (
            <article className="evidence-passage" key={passage.evidence_id}>
              <h4>Source passage {index + 1}</h4>
              <p>{passage.excerpt}</p>
              <p className="small-muted">Text similarity (cosine): {passage.similarity.toFixed(3)} (not suitability)</p>
              <details>
                <summary>Source references</summary>
                <ul>{passage.references.map((ref, i) => <li key={i}>
                  {ref.source_file}{ref.source_row === null ? "" : `, row ${ref.source_row}`} · {ref.source_field}
                  {ref.scale_id ? ` · ${ref.scale_id}: ${ref.value}; observed ${ref.date}` : ""}
                </li>)}</ul>
                <p><a href={result.source.source_url} target="_blank" rel="noreferrer">O*NET {result.source.release} source archive</a> · <a href={result.source.license_url} target="_blank" rel="noreferrer">License</a></p>
                <p className="small-muted">Evidence ID: <span className="evidence-id">{passage.evidence_id}</span></p>
              </details>
            </article>
          ))}
          <p className="small-muted">{result.attribution} Retrieved {result.source.retrieved_at}. US occupational source; Indian eligibility is unassessed.</p>
        </div>
      )}
    </details>
  );
}
