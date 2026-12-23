import { useState, useEffect, useRef } from "react";

const domains = [
  "English",
  "Foreign languages",
  "Athletics",
  "Science",
  "Spatial reasoning",
  "Mathematics",
];
const prompts = [
  "I have a record of doing well in this area.",
  "I can put what I learn here to practical use.",
  "I pick up new techniques in this area quickly.",
  "Even with practice, I feel unable to succeed in this area.",
  "I could use this subject in my future work.",
  "Compared with my classmates, I feel capable in this area.",
  "I find activities in this area dull.",
  "Tasks in this area usually feel straightforward to me.",
  "Developing in this area matters to me.",
  "I look forward to spending time on this subject.",
];
const presets = [
  ["Language enthusiast", [7, 6, 3, 4, 3, 4]],
  ["Spatial thinker", [4, 3, 4, 6, 7, 6]],
  ["Sports enthusiast", [4, 4, 7, 5, 4, 3]],
] as const;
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
const keyed = (value: number, index: number) =>
  [3, 6].includes(index % 10) ? 8 - value : value;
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
  const [domain, setDomain] = useState(0);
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
  const count = answers.filter(Boolean).length;
  return (
    <>
      <section>
        <small>Fictional walkthrough only</small>
        <h2>Academic self-concept questionnaire</h2>
        <p>
          Use a fictional student. These original prompts follow SCIBS scoring
          conventions. This demonstration has no validated assessment status.
          Answers go only to the local simulator when you run it, without
          account storage or Gemini. Leaving Research lab clears the form.
        </p>
        <fieldset disabled={busy}>
          <legend>Load a fictional example or complete all six domains</legend>
          <div className="lab-actions">
            {presets.map(([label, values]) => (
              <button
                key={label}
                onClick={() => {
                  update(
                    values.flatMap((n) => prompts.map((_, i) => keyed(n, i))),
                  );
                  setDomain(0);
                }}
              >
                {label}
              </button>
            ))}
            <button
              onClick={() => {
                update(Array(60).fill(0));
                setDomain(0);
              }}
            >
              Clear answers
            </button>
          </div>
          <div className="lab-progress">
            <progress max={60} value={count} aria-label="Questions answered" />{" "}
            {count} / 60 answered
          </div>
          <div className="lab-domains">
            {domains.map((name, i) => {
              const values = answers.slice(i * 10, i * 10 + 10);
              const done = values.filter(Boolean).length;
              return (
                <button
                  aria-pressed={domain === i}
                  key={name}
                  onClick={() => setDomain(i)}
                >
                  {name}
                  <span>
                    {done === 10
                      ? "Mean " +
                        (
                          values.map(keyed).reduce((a, b) => a + b, 0) / 10
                        ).toFixed(1)
                      : done + " / 10"}
                  </span>
                </button>
              );
            })}
          </div>
          <h3>
            {domain + 1}. {domains[domain]}
          </h3>
          <p>
            1 = completely false · 4 = midpoint · 7 = completely true. Items 4
            and 7 are worded negatively. Their contribution to the domain mean
            is 8 minus the answer.
          </p>
          {prompts.map((prompt, i) => {
            const index = 10 * domain + i;
            return (
              <label className="lab-question" key={index}>
                <span>
                  {i + 1}. {prompt}
                </span>
                <select
                  value={answers[index]}
                  onChange={(event) => {
                    const next = [...answers];
                    next[index] = Number(event.target.value);
                    update(next);
                  }}
                >
                  <option value={0}>Choose</option>
                  {[1, 2, 3, 4, 5, 6, 7].map((n) => (
                    <option key={n} value={n}>
                      {n}
                      {n === 1 ? " · False" : n === 7 ? " · True" : ""}
                    </option>
                  ))}
                </select>
              </label>
            );
          })}
          <div className="lab-actions">
            {count < 60 && (
              <button
                onClick={() => {
                  const offset = (domain + 1) * 10;
                  const n = answers
                    .slice(offset)
                    .concat(answers.slice(0, offset))
                    .indexOf(0);
                  setDomain(Math.floor(((n + offset) % 60) / 10));
                  document
                    .querySelector<HTMLButtonElement>(".lab-domains")
                    ?.scrollIntoView();
                }}
              >
                Next incomplete domain
              </button>
            )}
            <button className="lab-run" disabled={count !== 60} onClick={run}>
              {busy ? "Computing locally…" : "Compare models"}
            </button>
          </div>
        </fieldset>
        {error && (
          <p role="alert">
            Local inference unavailable. Start the research service with{" "}
            <code>python -m ml.scibs_dev.demo serve</code> on this computer,
            then retry. The dashboard works without it.
          </p>
        )}
      </section>
      {rows.length > 0 && <Panel rows={rows} />}
    </>
  );
}
