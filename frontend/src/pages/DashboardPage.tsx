import { methods, type Learned } from "../api/learned";
import { SourceNote } from "../components/SourceNote";
import { useContext, useState, useEffect, type FormEvent } from "react";
import {
  account,
  type Dashboard,
  type SavedItem,
  type Activity,
} from "../api/account";
import { AccountContext, notifyTabs } from "../components/Account";
import type { StudentProfile } from "../api/types";
import { Results } from "./LearningPlanPage";

const message = (e: unknown) =>
  e instanceof Error ? e.message : "Request failed. Try again.";
type Update = (path: string, body: unknown) => Promise<boolean>;

function SignIn() {
  const { refresh } = useContext(AccountContext);
  const [register, setRegister] = useState(false);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    setPending(true);
    setError("");
    try {
      await account(register ? "register" : "login", null, {
        username: data.get("username"),
        password: data.get("password"),
      });
      form.reset();
      notifyTabs();
      await refresh();
    } catch (err) {
      setError(message(err));
    } finally {
      setPending(false);
    }
  }
  return (
    <section className="career-page account-page">
      <span className="eyebrow">Student dashboard</span>
      <h1>{register ? "Create an account" : "Sign in"}</h1>
      <p>
        Save your choices and track your progress. You can also{" "}
        <a href="#career">browse anonymously</a>.
      </p>
      <form
        className="career-group login-form"
        onSubmit={submit}
        key={String(register)}
      >
        <label>
          Username
          <input
            name="username"
            autoComplete="username"
            required
            pattern="[a-zA-Z0-9_\-]{3,40}"
            minLength={3}
            maxLength={40}
          />
        </label>
        <small>
          Use a pseudonym with 3–40 letters, numbers, underscores or hyphens.
        </small>
        <label>
          Passphrase
          <input
            name="password"
            type="password"
            required
            autoComplete={register ? "new-password" : "current-password"}
            minLength={15}
            maxLength={128}
          />
        </label>
        <small>
          Use 15–128 characters. There is no password recovery in this local
          app.
        </small>
        {register && (
          <p>
            Registration stores a username, protected password hash and session.
            Saving profile data is a separate choice.
          </p>
        )}
        <button className="button primary" disabled={pending}>
          {register ? "Create account" : "Sign in"}
        </button>
        <button
          className="text-button"
          type="button"
          onClick={() => {
            setRegister(!register);
            setError("");
          }}
        >
          {register ? "Return to sign in" : "Create a student account"}
        </button>
        {error && <p role="alert">{error}</p>}
      </form>
    </section>
  );
}

function Feedback({ item, update }: { item: SavedItem; update: Update }) {
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    if (
      await update("feedback", {
        item: item.id,
        target: data.get("target"),
        rating: Number(data.get("rating")),
        comment: data.get("comment") || null,
        evaluation_consent: data.has("consent"),
      })
    )
      form.reset();
  }
  return (
    <details className="account-feedback">
      <summary>Optional feedback</summary>
      <form onSubmit={submit} className="login-form">
        <label>
          What are you rating?
          <select name="target">
            {item.kind === "roadmap" ? (
              <option value="roadmap">Roadmap</option>
            ) : (
              <>
                <option value="recommendation">Career recommendation</option>
                <option value="explanation">Source match explanation</option>
              </>
            )}
          </select>
        </label>
        <label>
          Helpfulness
          <select name="rating" required defaultValue="">
            <option value="" disabled>
              Choose 1 (low) to 5 (high)
            </option>
            {[1, 2, 3, 4, 5].map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </label>
        <label>
          Optional comment
          <textarea
            name="comment"
            maxLength={2000}
            placeholder="Leave out identifying details"
          />
        </label>
        <label className="account-check">
          <input type="checkbox" name="consent" required />I agree to store this
          rating and comment with the saved item's method and version for future
          research and evaluation.
        </label>
        <button className="button">Submit feedback</button>
      </form>
    </details>
  );
}

function SavedCard({ item, update }: { item: SavedItem; update: Update }) {
  function progress(p: Activity, state: string, milestone: boolean) {
    void update("progress", {
      item: item.id,
      resource: p.resource,
      state,
      milestone,
    });
  }
  return (
    <article className="career-group">
      <h3>
        <a href={"#career/" + item.career}>{item.title}</a>
      </h3>
      <p className="small-muted">
        {new Date(item.created * 1000).toLocaleDateString()} · {item.version} ·{" "}
        {item.career}
      </p>
      {item.kind === "recommendation" && (
        <>
          <p>
            Position {item.payload.rank} in your{" "}
            {methods[item.strategy as Learned] ??
              item.strategy.replace("_", " ")}{" "}
            preview
          </p>
          <details>
            <summary>
              {item.payload.rating !== undefined
                ? "Experimental prediction details"
                : "Source match explanation"}
            </summary>
            {item.payload.rating !== undefined && (
              <p>
                Experimental interest {item.payload.rating.toFixed(2)}/5 ·{" "}
                {item.payload.candidates} candidates · seed {item.payload.seed}.{" "}
                {item.payload.mean_rank != null &&
                  "Average rank " + item.payload.mean_rank + ". "}
                {["fusion", "combined"].includes(item.strategy) &&
                  "Fusion uses 100% GMF. "}
                Any source matches below are separate from the neural rating.
                This does not assess suitability.
              </p>
            )}
            {item.strategy === "skills_joint" && (
              <p>
                Experimental compatibility {item.payload.score?.toFixed(3)} ·{" "}
                {item.payload.candidates} occupations. Direct source overlaps
                are displayed separately.
              </p>
            )}
            {item.payload.profile_points != null && (
              <p>
                Profile points {item.payload.profile_points.toFixed(3)} ·
                profile rank {item.payload.profile_rank}
                {item.strategy === "hybrid" &&
                  ` · ${item.payload.profile_percent}% profile weight · interest rank ${item.payload.interest_rank}`}
              </p>
            )}
            <ul>
              {(
                item.payload.reasons ?? [
                  ...item.payload.interest_alignment,
                  ...item.payload.existing_preparation,
                ]
              ).map((reason, i) => (
                <li key={i}>
                  “{reason.input_text}” matched “
                  {reason.fact_text ?? reason.node_name}” · {reason.source_file}
                  {reason.source_row !== null
                    ? " row " + reason.source_row
                    : ""}
                </li>
              ))}
            </ul>
            <small>Catalogue generation {item.generation}</small>
            <SourceNote source={item.payload.source} />
          </details>
        </>
      )}
      {item.kind === "roadmap" && (
        <>
          {item.outdated && (
            <p className="error-panel">
              Source data changed or expired. This is a historical plan.{" "}
              <a href={"#learning-plan/" + item.career}>Build a current plan</a>
              .
            </p>
          )}
          <p>
            <strong>
              {item.completed} of {item.progress.length} activities completed
            </strong>{" "}
            · {item.progress.filter((p) => p.milestone).length} milestones
            marked
          </p>
          <progress
            aria-label="Activities completed"
            value={item.completed}
            max={item.progress.length}
          />
          <p className="small-muted">
            Your completion records do not verify proficiency.
          </p>
          {item.payload.steps.map(({ resource: r }, i) => {
            const p = item.progress.find((a) => a.resource === r.id)!;
            return (
              <div className="activity" data-state={p.state} key={r.id}>
                <strong>
                  {i + 1}. {r.title}
                </strong>
                <p>{r.activity}</p>
                <label>
                  Activity status
                  <select
                    aria-label={"Status for " + r.title}
                    value={p.state}
                    onChange={(e) => progress(p, e.target.value, !!p.milestone)}
                  >
                    <option value="not_started">Not started</option>
                    <option value="in_progress">In progress</option>
                    <option value="completed">Completed</option>
                  </select>
                </label>
                <label className="account-check">
                  <input
                    type="checkbox"
                    checked={!!p.milestone}
                    onChange={(e) => progress(p, p.state, e.target.checked)}
                  />
                  Milestone achieved · {r.milestone}
                </label>
              </div>
            );
          })}
          <details>
            <summary>Revisit full roadmap</summary>
            <Results plan={item.payload} historical={item.outdated} />
            <SourceNote source={item.payload.source} />
          </details>
        </>
      )}
      {item.kind !== "bookmark" && (
        <>
          {Object.entries(item.ratings).map(([target, rating]) => (
            <p key={target}>
              Your {target} rating · {rating}/5
            </p>
          ))}
          <Feedback item={item} update={update} />
        </>
      )}
      <button
        type="button"
        className="text-button"
        onClick={() => {
          if (
            confirm("Remove this saved item and related progress and feedback?")
          )
            void update("remove", { item: item.id });
        }}
      >
        Remove {item.kind}
      </button>
    </article>
  );
}

export function DashboardPage({
  edit,
}: {
  edit: (profile: StudentProfile) => void;
}) {
  const { session, loading, refresh } = useContext(AccountContext);
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let current = true;
    setData(null);
    setError("");
    if (session?.storage)
      account<Dashboard>("dashboard", session)
        .then((value) => {
          if (current) setData(value);
        })
        .catch((e) => {
          if (current) {
            setData(null);
            setError(message(e));
          }
        });
    return () => {
      current = false;
    };
  }, [session]);
  if (loading) return <p role="status">Checking your session…</p>;
  if (!session) return <SignIn />;
  async function update(path: string, body: unknown) {
    if (busy) return false;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await account(path, session, body);
      if (
        ["logout", "delete"].includes(path) ||
        (path === "consent" && session?.storage)
      ) {
        notifyTabs();
        location.reload();
        return true;
      }
      if (path === "consent") await refresh();
      else setData(await account<Dashboard>("dashboard", session));
      setNotice(path === "feedback" ? "Feedback saved." : "Dashboard updated.");
      return true;
    } catch (e) {
      setError(message(e));
      return false;
    } finally {
      setBusy(false);
    }
  }
  const profile = data?.profile;
  return (
    <section className="career-page account-page">
      <span className="eyebrow">Student dashboard</span>
      <div className="account-actions">
        <h1>{session.username}</h1>
        <button
          type="button"
          className="button"
          disabled={busy}
          onClick={() => update("logout", {})}
        >
          Sign out
        </button>
      </div>
      {error && (
        <p className="error-panel" role="alert">
          {error}
        </p>
      )}
      <p role="status">{busy ? "Updating…" : notice}</p>
      <fieldset disabled={busy} className="account-body">
        {!session.storage ? (
          <form
            className="career-group"
            onSubmit={(e) => {
              e.preventDefault();
              void update("consent", { enabled: true });
            }}
          >
            <h2>Choose what to keep</h2>
            <p>
              Enable storage to save your profile, bookmarks, recommendation
              matches with your inputs, roadmaps and progress in this local
              database until you remove them. Withdrawing deletes these records
              and associated feedback. Gemini has separate consent.
            </p>
            <label className="account-check">
              <input required type="checkbox" />I consent to storing the
              personal data I explicitly save.
            </label>
            <button className="button primary">Enable storage</button>
          </form>
        ) : !data ? (
          error ? (
            <button
              type="button"
              className="button"
              onClick={() => location.reload()}
            >
              Reload dashboard
            </button>
          ) : (
            <p role="status">Loading your saved items…</p>
          )
        ) : (
          <>
            <h2>Student profile</h2>
            {profile ? (
              <div className="career-group">
                <p>
                  {[
                    profile.education.level,
                    profile.education.field_of_study,
                    ...profile.subjects,
                  ]
                    .filter(Boolean)
                    .join(" · ") || "Education unspecified"}
                </p>
                <p>
                  Interests · {profile.interests.join(", ") || "Unspecified"}
                </p>
                {(
                  ["qualifications", "projects", "certifications"] as const
                ).map(
                  (field) =>
                    profile[field]?.length > 0 && (
                      <p key={field}>
                        {field[0].toUpperCase() + field.slice(1)} ·{" "}
                        {profile[field].join("; ")}
                      </p>
                    ),
                )}
                <p>
                  Skills ·{" "}
                  {profile.skills
                    .map(
                      (s) =>
                        s.name +
                        " (" +
                        s.possession.replaceAll("_", " ") +
                        (s.source === "resume_self_reported"
                          ? ", résumé self-report)"
                          : ")"),
                    )
                    .join(", ") || "Unreported"}
                </p>
                <button className="button" onClick={() => edit(profile)}>
                  View and edit profile
                </button>
              </div>
            ) : (
              <p>
                <a href="#profile">Validate and save your profile</a> to revisit
                it here.
              </p>
            )}
            {(["roadmap", "recommendation", "bookmark"] as const).map(
              (kind) => {
                const entries = data.items.filter((i) => i.kind === kind);
                return (
                  <section key={kind}>
                    <h2>
                      {
                        {
                          roadmap: "Learning progress",
                          recommendation: "Recommendation history",
                          bookmark: "Bookmarks",
                        }[kind]
                      }
                    </h2>
                    {entries.length ? (
                      entries.map((i) => (
                        <SavedCard key={i.id} item={i} update={update} />
                      ))
                    ) : (
                      <p>
                        No saved items yet.{" "}
                        <a
                          href={
                            kind === "recommendation" ? "#results" : "#career"
                          }
                        >
                          Explore careers
                        </a>
                      </p>
                    )}
                  </section>
                );
              },
            )}
          </>
        )}
        <details className="career-group">
          <summary>Privacy and deletion</summary>
          {session.storage && (
            <div className="account-actions">
              <button
                type="button"
                className="button"
                onClick={() => {
                  if (
                    confirm(
                      "Withdraw evaluation consent and delete all your feedback?",
                    )
                  )
                    void update("feedback/withdraw", {});
                }}
              >
                Withdraw and delete feedback
              </button>
              <button
                type="button"
                className="button"
                onClick={() => {
                  if (
                    confirm(
                      "Delete your saved profile, history, bookmarks, plans, progress and feedback? Your login stays active.",
                    )
                  )
                    void update("consent", { enabled: false });
                }}
              >
                Withdraw storage consent
              </button>
            </div>
          )}
          <form
            className="login-form"
            onSubmit={(e) => {
              e.preventDefault();
              const form = e.currentTarget;
              const password = new FormData(form).get("password");
              form.reset();
              if (
                confirm(
                  "Permanently delete your account and all associated records?",
                )
              )
                void update("delete", { password });
            }}
          >
            <label>
              Confirm passphrase to delete account
              <input
                required
                type="password"
                name="password"
                autoComplete="current-password"
              />
            </label>
            <button className="button danger">Delete account and data</button>
          </form>
        </details>
      </fieldset>
    </section>
  );
}
