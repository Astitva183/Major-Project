import { useState } from "react";
import type { Matches, Question } from "../../api/matches";
import type { StudentProfile } from "../../api/types";
import { unusedInRanking } from "../../lib/ranking";
import { count, listNames, nameKey, shortName } from "../../lib/text";
import { MAX_CONTEXTS } from "../../state/draft";
import { useStore } from "../../state/store";

const headings = {
  none: "We couldn’t match any of your skills yet",
  sparse: "This is a rough first look",
  limited: "A little more would sharpen this list",
  good: "",
};

/** Skills the student has that the ranking left out, by the reason. */
function leftOut(data: Matches, { skills }: StudentProfile) {
  const excluded = new Set(data.excluded.map(nameKey));
  const out = skills.filter((s) => s.possession === "has_skill" && excluded.has(nameKey(s.name)));
  // A listed skill is also left out when a "not yet" kept as a note names the same tool.
  const doubt = skills.some((s) => s.possession !== "has_skill" && !s.canonical_element_id);
  const listed = out.filter((s) => s.canonical_element_id);
  const names = (some: typeof out) => some.map((s) => shortName(s.name));
  return {
    tools: names(listed.filter((s) => unusedInRanking(s) || !doubt)),
    twice: names(listed.filter((s) => !unusedInRanking(s) && doubt)),
    unlisted: names(out.filter((s) => !s.canonical_element_id)),
  };
}

/** Plain words for how much the profile gave us to work with. */
export function StrengthNotice({ data, ranked }: { data: Matches; ranked: StudentProfile }) {
  const { level, recognized, suggestions, questions = [] } = data.profile_strength;
  if (level === "good") return null;
  const { tools } = leftOut(data, ranked);
  const only = level === "none" && tools.length > 0;
  return (
    <section className="notice tip strength" aria-labelledby="strength-title">
      <h2 id="strength-title">
        {only ? "Add another skill to get matches" : (headings[level] ?? "Add more to your profile")}
      </h2>
      {only && (
        <p>
          {listNames(tools)} {tools.length === 1 ? "counts" : "count"} when you compare careers, but{" "}
          {tools.length === 1 ? "it can’t" : "they can’t"} change your matches yet. Add another
          skill you have, such as Writing or Mathematics.
        </p>
      )}
      {level !== "none" && (
        <p>
          These matches use {count(recognized, "skill")}. That’s enough to start exploring, but many
          careers look alike from here.
        </p>
      )}
      <ul className="bullets">
        {suggestions.map((tip) => (
          <li key={tip}>{tip}</li>
        ))}
      </ul>
      {questions.length > 0 && <Questions questions={questions} />}
      <div className="row">
        <a className="button small" href="#profile">
          {questions.length ? "Add something else" : "Add to my profile"}
        </a>
        {level === "none" && (
          <a className="button small" href="#career">
            Browse careers
          </a>
        )}
      </div>
    </section>
  );
}

/** Asked because the answers would separate the careers now in front. Nothing is ticked first. */
function Questions({ questions }: { questions: Question[] }) {
  const { draft, putSkill, setContexts } = useStore();
  const [ticked, setTicked] = useState<string[]>([]);
  function add() {
    const chosen = questions.filter((q) => ticked.includes(q.key));
    for (const q of chosen)
      if (q.kind === "skill")
        putSkill({
          name: q.name,
          canonical_element_id: q.key,
          possession: "has_skill",
          proficiency: "unknown",
          source: "self_reported",
        });
    const enjoyed = chosen.filter((q) => q.kind === "activity");
    if (enjoyed.length)
      setContexts(
        [
          ...draft.contexts,
          ...enjoyed.map(({ key, name }) => ({ role: "activity", key, name, confirmed: true })),
        ].slice(0, MAX_CONTEXTS) as typeof draft.contexts,
      );
  }
  return (
    <fieldset className="questions">
      <legend>Do any of these fit you?</legend>
      <p className="fine">
        These would help most to tell your matches apart. Tick only what’s true. Leaving one blank
        doesn’t count against you.
      </p>
      {questions.map((q) => (
        <label key={q.key} className="check">
          <input
            type="checkbox"
            checked={ticked.includes(q.key)}
            onChange={(e) =>
              setTicked((now) =>
                e.target.checked ? [...now, q.key] : now.filter((key) => key !== q.key),
              )
            }
          />
          <span>
            {q.kind === "skill" ? "I’ve used or practised " : "I’d enjoy this: "}
            <strong>{shortName(q.name)}</strong>
          </span>
        </label>
      ))}
      <button type="button" className="button small" disabled={!ticked.length} onClick={add}>
        Add what I ticked
      </button>
    </fieldset>
  );
}

/** Say what was left out of matching and why, so nothing disappears silently. */
export function LeftOut({
  data,
  ranked,
  profile,
}: {
  data: Matches;
  /** The answers these matches were made from. */
  ranked: StudentProfile;
  /** The answers now. A later "not yet" is left out too, without changing the list. */
  profile: StudentProfile;
}) {
  const { tools, twice, unlisted } = leftOut(data, ranked);
  const known = new Set(ranked.skills.map((s) => nameKey(s.name)));
  const answered = profile.skills
    .filter((s) => s.possession !== "has_skill")
    .map((s) => shortName(s.name));
  const notes = data.excluded.filter((name) => !known.has(nameKey(name)));
  const parts = [
    // With no matches at all, the notice above has already said this.
    tools.length > 0 &&
      data.suggestions.length > 0 &&
      `${listNames(tools)} ${tools.length === 1 ? "counts when you compare careers, but doesn’t" : "count when you compare careers, but don’t"} change your matches yet.`,
    twice.length > 0 &&
      `${listNames(twice)} ${twice.length === 1 ? "was" : "were"} left out because your profile has two different answers.`,
    unlisted.length > 0 &&
      `${listNames(unlisted)} ${unlisted.length === 1 ? "isn’t" : "aren’t"} on the O*NET list we match with.`,
    answered.length &&
      `${listNames(answered)} ${answered.length === 1 ? "was" : "were"} left out because you marked ${answered.length === 1 ? "it" : "them"} not yet or not sure.`,
    notes.length &&
      `Your notes (${notes.join(", ")}) don’t affect the order until you add them under “Study, interests and goals”.`,
  ].filter(Boolean);
  if (!parts.length) return null;
  return <p className="quiet left-out">{parts.join(" ")}</p>;
}
