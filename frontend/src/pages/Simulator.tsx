import { useState, useEffect, useRef } from "react";

import { Academic } from "../components/Academic";
const methods = {
  gmf: "GMF",
  gcn: "GCN",
  fusion: "Fusion",
  control: "Graph-free",
  ridge: "Ridge",
  mean: "Mean",
};
type Method = keyof typeof methods;
type Prediction = { code: string; title: string } & Record<Method, number>;
const keys = Object.keys(methods) as Method[];
function Panel({ rows }: { rows: Prediction[] }) {
  const [sort, setSort] = useState<Method>("gmf");
  const ordered = rows
    .slice()
    .sort((a, b) => b[sort] - a[sort] || a.code.localeCompare(b.code));
  return (
    <section id="simulation-results" tabIndex={-1}>
      <small>Experimental interest · seed 42 · 48 occupations</small>
      <h2>Compare predicted ratings</h2>
      <p>
        Each value is an expected interest rating from 1 to 5. It does not
        measure ability, suitability or job prospects. Differences between close
        scores can be unstable.
      </p>
      <p>
        Fusion uses 100% GMF and 0% GCN. Graph-free removes messages from the
        matched GCN. Ridge uses six composites and penalty 0.1. Mean ignores the
        questionnaire.
      </p>
      <label>
        Order by model
        <select
          value={sort}
          onChange={(e) => setSort(e.target.value as Method)}
        >
          {keys.map((k) => (
            <option key={k} value={k}>
              {methods[k]}
            </option>
          ))}
        </select>
      </label>
      <div
        className="research-scroll"
        role="region"
        tabIndex={0}
        aria-label="All occupation scores"
      >
        <table>
          <thead>
            <tr>
              <th>Occupation</th>
              {keys.map((k) => (
                <th key={k} aria-sort={sort === k ? "descending" : undefined}>
                  {methods[k]}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ordered.map((r) => (
              <tr key={r.code}>
                <th scope="row">
                  {r.title}
                  <span>{r.code}</span>
                </th>
                {keys.map((k) => (
                  <td key={k} className={k === sort ? "lab-sorted" : ""}>
                    {r[k].toFixed(2)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
export default function Simulator() {
  const [answers, setAnswers] = useState<number[]>(() => Array(60).fill(0));

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [rows, setRows] = useState<Prediction[]>([]);
  const controller = useRef<AbortController | null>(null);
  useEffect(() => () => controller.current?.abort(), []);
  useEffect(() => {
    if (rows.length) document.getElementById("simulation-results")?.focus();
  }, [rows]);
  function update(next: number[]) {
    setRows([]);
    setError(false);
    setAnswers(next);
  }
  async function run() {
    const request = new AbortController();
    controller.current = request;
    setBusy(true);
    setError(false);
    setRows([]);
    const timer = setTimeout(() => request.abort(), 10000);
    try {
      const response = await fetch("http://127.0.0.1:8011/simulate", {
        method: "POST",
        credentials: "omit",
        referrerPolicy: "no-referrer",
        redirect: "error",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers }),
        signal: request.signal,
      });
      if (!response.ok) throw Error();
      const data: Prediction[] = await response.json();
      if (
        data.length !== 48 ||
        new Set(data.map((row) => row.code)).size !== 48 ||
        !data.every(
          (row) =>
            typeof row.title === "string" &&
            typeof row.code === "string" &&
            keys.every(
              (k) => Number.isFinite(row[k]) && row[k] >= 1 && row[k] <= 5,
            ),
        )
      )
        throw Error();
      setRows(data);
    } catch {
      setError(true);
    } finally {
      clearTimeout(timer);
      setBusy(false);
    }
  }

  return (
    <>
      <section>
        <small>Historical models · fictional walkthrough only</small>
        <h2>Academic self-concept questionnaire</h2>
        <p>
          Use a fictional student. These original prompts follow SCIBS scoring
          conventions. This demonstration has no validated assessment status.
          Answers go only to the local simulator when you run it, without
          account storage or Gemini. Leaving Research lab clears the form.
        </p>
        <Academic answers={answers} update={update} busy={busy} run={run} />
        {error && (
          <p role="alert">
            Historical simulator unavailable. Restart the launcher with{" "}
            <code>python -m scripts.start --research</code> on this computer,
            then retry. The dashboard works without it.
          </p>
        )}
      </section>
      {rows.length > 0 && <Panel rows={rows} />}
    </>
  );
}
