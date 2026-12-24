import { useState } from "react";
import { BASE } from "../api/base";
import type { ContextChoice } from "../api/types";

const fields: Record<string, string> = {
  field: "field_of_study",
  subject: "subjects",
  interest: "interests",
  activity: "preferred_activities",
  career: "goals",
  learning: "goals",
};
const roles: Record<string, string> = {
  field: "Field of study",
  subject: "Studied subject",
  knowledge: "Knowledge I report",
  domain: "Domain to explore",
  interest: "Career interest",
  activity: "Preferred activity",
  career: "Career goal",
  learning: "Learning goal",
};
type Option = { key: string; kind: string; name: string };

export function ContextReview({
  items,
  update,
}: {
  items: ContextChoice[];
  update: (next: ContextChoice[]) => void;
}) {
  const [role, setRole] = useState("domain");
  const [query, setQuery] = useState("");
  const [options, setOptions] = useState<Option[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function search() {
    setBusy(true);
    setMessage("Checking the local graph…");
    setOptions([]);
    try {
      const res = await fetch(BASE + "/recommendations/context", {
        method: "POST",
        credentials: "omit",
        redirect: "error",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
        signal: AbortSignal.timeout(120000),
      });
      if (!res.ok) throw new Error();
      const rows: Option[] = await res.json();
      setOptions(rows);
      setMessage(
        rows.length
          ? "Confirm only the meaning you intend."
          : "No supported match. Try a more specific subject or task.",
      );
    } catch {
      setMessage("Search unavailable. You can continue with confirmed skills.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="exploration-details context-review">
      <summary>Review study areas and career direction (optional)</summary>
      <p>
        Only choices you confirm here affect the context score. A study area
        does not prove a skill. You can explore a different field.
      </p>
      <label>
        Use this as
        <select
          disabled={busy}
          value={role}
          onChange={(e) => setRole(e.target.value)}
        >
          {Object.entries(roles).map(([id, label]) => (
            <option value={id} key={id}>
              {label}
            </option>
          ))}
        </select>
      </label>
      {fields[role] && (
        <button
          type="button"
          disabled={busy}
          onClick={(e) => {
            const field = e.currentTarget.form?.elements.namedItem(
              fields[role],
            );
            const value =
              field && "value" in field
                ? String(field.value).split(/[,\n]/)[0].trim()
                : "";
            setOptions([]);
            setQuery(value.slice(0, 120));
            setMessage(
              value
                ? "Check this first entry or edit it before searching."
                : "Enter a term below or complete the corresponding profile field.",
            );
          }}
        >
          Use first profile entry
        </button>
      )}
      <label>
        Knowledge area or task
        <input
          value={query}
          maxLength={120}
          placeholder="e.g. design electrical systems"
          disabled={busy}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              if (query.trim()) void search();
            }
          }}
          onChange={(e) => {
            setOptions([]);
            setMessage("");
            setQuery(e.target.value);
          }}
        />
      </label>
      <button
        type="button"
        className="button"
        disabled={busy || !query.trim()}
        onClick={search}
      >
        Search context
      </button>
      <p role="status">{message}</p>
      {options.map((o) => (
        <p key={o.key}>
          <button
            type="button"
            className="button"
            disabled={
              items.length >= 16 ||
              items.some((i) => i.key === o.key && i.role === role)
            }
            onClick={() => {
              update([
                ...items,
                { role, key: o.key, name: o.name, confirmed: true },
              ]);
              setOptions([]);
              setQuery("");
              setMessage("");
            }}
          >
            Confirm {roles[role]} · {o.name}
          </button>
        </p>
      ))}
      {items.length === 16 && <p>Remove a choice to add another.</p>}
      {items.map((i, index) => (
        <p key={i.role + i.key}>
          {roles[i.role]} · {i.name}{" "}
          <button
            type="button"
            onClick={() => update(items.filter((_, j) => j !== index))}
          >
            Remove
          </button>
        </p>
      ))}
    </details>
  );
}
