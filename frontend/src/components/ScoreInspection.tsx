import { useState } from "react";
import { BASE } from "../api/base";
import type { StudentProfile } from "../api/types";

type Trace = {
  occupation_id: string;
  gcn: number;
  gmf: number;
  raw: number;
  mean: number;
  std: number;
  standardized: number;
  gate: number;
  evidence: number;
  context: number;
  score: number;
  reconstructed: number;
  features: number[];
  coefficients: number[];
};

const features = [
  "Overlap", "Specificity-weighted overlap", "Skill share", "Software share",
  "Other share", "Importance", "Degree-adjusted overlap",
];

export function ScoreInspection({ profile, code, score }: {
  profile: StudentProfile;
  code: string;
  score: number;
}) {
  const [trace, setTrace] = useState<Trace>();
  const [status, setStatus] = useState("");
  async function inspect() {
    setStatus("Checking the frozen score…");
    try {
      const res = await fetch(BASE + "/recommendations/skills/inspect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(profile),
        credentials: "omit",
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(30000),
      });
      if (!res.ok) throw new Error();
      const rows: Trace[] = await res.json();
      const t = rows.find((r) => r.occupation_id === code);
      if (!t || t.score !== score || Math.abs(t.reconstructed - score) > 1e-5)
        throw new Error();
      setTrace(t);
      setStatus("");
    } catch {
      setStatus("Unable to verify this score. Close and reopen to retry.");
    }
  }
  return (
    <details onToggle={(e) => {
      if (e.currentTarget.open && !trace) void inspect();
    }}>
      <summary>Inspect score calculation</summary>
      {status && <p role="status">{status}</p>}
      {trace && (
        <>
          <p>Raw GCN {trace.gcn.toFixed(5)} + GMF {trace.gmf.toFixed(5)} = {trace.raw.toFixed(5)}.
            Panel mean {trace.mean.toFixed(5)}, population SD {trace.std.toFixed(5)}.</p>
          <p>Standardized neural {trace.standardized.toFixed(5)} + gated evidence {trace.evidence.toFixed(5)} + context {trace.context.toFixed(5)} = {trace.reconstructed.toFixed(5)} (rounded).</p>
          <p>Evidence gate {trace.gate.toFixed(5)} multiplies the sum of these products.</p>
          <ul>{features.map((name, i) => (
            <li key={name}>{name} · {trace.features[i].toFixed(5)} × {trace.coefficients[i].toFixed(5)}</li>
          ))}</ul>
          <details>
            <summary>Vectors and attention weights</summary>
            <p>Internal calculations only. Attention does not establish causes or eligibility.</p>
            <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>
              {JSON.stringify(trace, null, 2)}
            </pre>
          </details>
        </>
      )}
    </details>
  );
}
