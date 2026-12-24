import { useState, useEffect, useRef } from "react";
import { BASE } from "../api/base";
type Candidate = {
  element_id: string;
  name: string;
  description: string | null;
  match: string;
};

export function ConceptReview({
  text,
  choose,
}: {
  text: string;
  choose: (choice: Candidate) => void;
}) {
  const [rows, setRows] = useState<Candidate[]>();
  const [message, setMessage] = useState("");
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  async function search() {
    const controller = new AbortController();
    active.current = controller;
    setMessage("Searching the supported vocabulary locally…");
    try {
      const r = await fetch(BASE + "/skills/normalize?supported=true", {
        method: "POST",
        body: JSON.stringify({ skills: [text] }),
        headers: { "Content-Type": "application/json" },
        credentials: "omit",
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.any([
          controller.signal,
          AbortSignal.timeout(120000),
        ]),
      });
      if (!r.ok) throw new Error();
      const body = await r.json();
      if (body.method !== "cc-sk1-review-v1") throw new Error();
      setRows(body.mappings[0].candidates);
      setMessage("");
    } catch {
      if (!controller.signal.aborted)
        setMessage(
          "Lookup unavailable. You can still enter an exact skill name.",
        );
    }
  }
  return (
    <span className="concept-review">
      {!rows && (
        <button
          type="button"
          className="text-button"
          disabled={message.startsWith("Searching")}
          onClick={search}
        >
          Find supported concepts
        </button>
      )}
      {message && <span role="status">{message}</span>}
      {rows && (
        <span role="status">
          {rows.length
            ? "Choose only an intended concept, then confirm possession. Similarity can be misleading."
            : "No supported suggestion found. Try a specific skill or tool."}
        </span>
      )}
      {rows?.map((row) => (
        <button
          key={row.element_id}
          type="button"
          className="text-button"
          onClick={() => {
            setRows(undefined);
            choose(row);
          }}
        >
          Use {row.name} · {row.match.replace("_", " ")} · {row.description}
        </button>
      ))}
    </span>
  );
}
