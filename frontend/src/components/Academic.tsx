import { useRef, useState } from "react";
import "../pages/research.css";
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
const keyed = (value: number, index: number) =>
  [3, 6].includes(index % 10) ? 8 - value : value;

export function Academic({
  answers,
  update,
  busy,
  run,
}: {
  answers: number[];
  update: (next: number[]) => void;
  busy: boolean;
  run?: () => void;
}) {
  const [example, setExample] = useState("");
  const [domain, setDomain] = useState(0);
  const top = useRef<HTMLHeadingElement>(null);
  function move(index: number) {
    setDomain(index);
    requestAnimationFrame(() => {
      top.current?.focus({ preventScroll: true });
      top.current?.scrollIntoView({ block: "start" });
    });
  }
  const count = answers.filter(Boolean).length;
  return (
    <fieldset disabled={busy}>
      <legend>
        Fictional presets · replace all answers for a demonstration
      </legend>
      <div className="lab-actions">
        {presets.map(([label, values]) => (
          <button
            key={label}
            onClick={() => {
              setExample(label);
              update(values.flatMap((n) => prompts.map((_, i) => keyed(n, i))));
              setDomain(0);
            }}
          >
            {label}
          </button>
        ))}
        <button
          onClick={() => {
            setExample("");
            update(Array(60).fill(0));
            setDomain(0);
          }}
        >
          Clear answers
        </button>
      </div>
      {example && (
        <p role="status">
          Fictional example · {example}. You can edit any answer.
        </p>
      )}
      <div className="lab-progress" aria-live="polite">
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
              onClick={() => move(i)}
            >
              {name}
              <span>
                {done === 10
                  ? "Mean " +
                    (values.map(keyed).reduce((a, b) => a + b, 0) / 10).toFixed(
                      1,
                    )
                  : done + " / 10 · incomplete"}
              </span>
            </button>
          );
        })}
      </div>
      <h3 ref={top} tabIndex={-1}>
        Domain {domain + 1} of 6 · {domains[domain]}
      </h3>
      <p>
        1 = completely false · 4 = midpoint · 7 = completely true. Items 4 and 7
        are worded negatively. Their contribution to the domain mean is 8 minus
        the answer.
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
                setExample("");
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
        <button disabled={domain === 0} onClick={() => move(domain - 1)}>
          Previous domain
        </button>
        {domain < domains.length - 1 && (
          <button className="lab-run" onClick={() => move(domain + 1)}>
            Next domain
          </button>
        )}
        {count < 60 && (
          <button
            onClick={() => {
              const offset = (domain + 1) * 10;
              const n = answers
                .slice(offset)
                .concat(answers.slice(0, offset))
                .indexOf(0);
              move(Math.floor(((n + offset) % 60) / 10));
            }}
          >
            Next incomplete domain
          </button>
        )}
        {run && (
          <button className="lab-run" disabled={count !== 60} onClick={run}>
            {busy ? "Computing locally…" : "Compare models"}
          </button>
        )}
      </div>
    </fieldset>
  );
}
