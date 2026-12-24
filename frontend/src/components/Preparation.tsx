import { useState } from "react";
import { BASE } from "../api/base";

type Observation = {
  name: string;
  kind: string;
  file: string;
  row: number;
  value: number | null;
  date: string;
};
type Data = {
  zone?: { education: string; training: string; experience: string; row: number };
  related?: { code: string; name: string; row: number }[];
  observations: Observation[]; attribution: string };
const reading: Record<string, [string, string, string]> = {
  Mechanical: [
    "Classical Mechanics",
    "https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/pages/syllabus/",
    "Single Variable Calculus is a corequisite.",
  ],
  Physics: [
    "Classical Mechanics",
    "https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/pages/syllabus/",
    "Single Variable Calculus is a corequisite.",
  ],
  "Engineering and Technology": [
    "Circuits and Electronics",
    "https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/pages/syllabus/",
    "Requires Electricity and Magnetism and Differential Equations.",
  ],
  "Economics and Accounting": [
    "Introduction to Financial and Managerial Accounting",
    "https://ocw.mit.edu/courses/15-501-introduction-to-financial-and-managerial-accounting-spring-2004/pages/syllabus/",
    "Check the syllabus for preparation.",
  ],
  "Computers and Electronics": [
    "Introduction to Computer Science and Programming in Python",
    "https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/pages/syllabus/",
    "Check the syllabus for preparation.",
  ],
};
export function Preparation({ code }: { code: string }) {
  const [data, setData] = useState<Data>();
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(false);
  async function load() {
    setBusy(true);
    setError(false);
    try {
      const r = await fetch(
        BASE + "/careers/" + encodeURIComponent(code) + "/context",
        {
          credentials: "omit",
          redirect: "error",
          signal: AbortSignal.timeout(30000),
        },
      );
      if (!r.ok) throw new Error();
      const d: Data = await r.json();
      setData(d);
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }
  const obs = data?.observations ?? [];
  const knowledge = obs
    .filter((r) => r.kind === "Knowledge" && Number(r.value) >= 3)
    .sort((a, b) => Number(b.value) - Number(a.value));
  const prep = obs
    .filter((r) => r.kind === "Education")
    .sort((a, b) => Number(b.value) - Number(a.value))[0];
  return (
    <details
      className="career-group"
      onToggle={(e) => {
        if (e.currentTarget.open && !data && !busy) void load();
      }}
    >
      <summary>Knowledge, tasks and typical preparation</summary>
      {busy && <p role="status">Loading O*NET observations…</p>}
      {error && (
        <p role="alert">Context unavailable. Close and reopen to retry.</p>
      )}
      {data && (
        <>
          <p>
            US occupational observations only. A skill match does not establish
            eligibility. Check Indian education and licensing rules separately.
          </p>
          {obs
            .filter((r) => r.kind === "JobZone")
            .map((r) => (
              <p key={r.row}>
                {r.name} · {r.file}, row {r.row}
              </p>
            ))}
          {data.zone && (
            <>
              <p><strong>Typical education</strong> · {data.zone.education}</p>
              <p><strong>Training</strong> · {data.zone.training}</p>
              <p><strong>Experience</strong> · {data.zone.experience}</p>
              <small>US group guidance · Job Zone Reference.txt, row {data.zone.row}</small>
            </>
          )}
          {data.related?.map((r) => (
            <p key={r.code}>
              Related occupation · {r.name} · {r.code} · Related Occupations.txt, row {r.row}
            </p>
          ))}
          {prep && Number(prep.value) > 0 && (
            <p>
              Largest published education response share shown here ·{" "}
              {prep.name} ({prep.value}%) · {prep.file}, row {prep.row}
            </p>
          )}
          {!knowledge.length && (
            <p>No supported knowledge ratings of at least 3/5.</p>
          )}
          {knowledge.map((r) => {
            const resource = reading[r.name];
            return (
              <p key={r.row}>
                <strong>{r.name}</strong> · importance {r.value}/5 · {r.file},
                row {r.row} {r.date}
                {resource && (
                  <>
                    <br />
                    Optional study ·{" "}
                    <a href={resource[1]} target="_blank" rel="noreferrer">
                      MIT OpenCourseWare · {resource[0]}
                    </a>{" "}
                    {resource[2]}
                  </>
                )}
              </p>
            );
          })}
          {obs
            .filter((r) => r.kind === "Task")
            .slice(0, 3)
            .map((r) => (
              <p key={r.row}>
                {r.name} · {r.file}, row {r.row}
              </p>
            ))}
          <p className="field-help">{data.attribution}</p>
        </>
      )}
    </details>
  );
}
