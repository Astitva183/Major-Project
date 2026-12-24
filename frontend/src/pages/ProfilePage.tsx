import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError, validateProfile } from "../api/client";
import type {
  ProfileValidationResponse,
  Proficiency,
  SkillPossession,
  StudentProfile,
} from "../api/types";
import { ContextReview } from "../components/ContextReview";
import { ConceptReview } from "../components/ConceptReview";
import { Academic } from "../components/Academic";
import { ResumeReview } from "../components/ResumeReview";
import { sections, type Additions } from "../api/resumes";
import { Save } from "../components/Account";
import { Icon } from "../components/Icon";

const splitList = (value: string) =>
  value
    .split(/[,\n]/)
    .map((item) => item.trim())
    .filter(Boolean);
const optionalBoolean = (value: string): boolean | null =>
  value === "" ? null : value === "yes";
const optionalText = (value: string): string | null => value.trim() || null;
const possessionLabels: Record<SkillPossession, string> = {
  has_skill: "You say you have this skill",
  does_not_have_skill: "You say you do not have this skill",
  unknown: "Not sure whether you have this skill",
};
const stageLabels = {
  unknown: "Not answered",
  studying: "Currently studying",
  completed: "Completed my studies",
  exploring: "Exploring what to study",
};

export function ProfilePage({
  initial,
  active,
  onExplore,
  onInvalidate,
  onValidated,
}: {
  initial?: StudentProfile;
  active: boolean;
  onExplore: (profile: StudentProfile, answers: number[]) => void;
  onValidated: (skills: StudentProfile["skills"]) => void;
  onInvalidate: (keepSkills?: boolean) => void;
}) {
  const [choices, setChoices] = useState(initial?.contexts ?? []);
  const [answers, setAnswers] = useState<number[]>(() => Array(60).fill(0));
  const count = answers.filter(Boolean).length;
  const form = useRef<HTMLFormElement>(null);
  const [context, setContext] = useState({
    qualifications: initial?.qualifications?.join("\n") ?? "",
    projects: initial?.projects?.join("\n") ?? "",
    certifications: initial?.certifications?.join("\n") ?? "",
  });
  const [skills, setSkills] = useState<
    (StudentProfile["skills"][number] & { id: number })[]
  >(
    initial?.skills.length
      ? initial.skills.map((skill, id) => ({ ...skill, id }))
      : [
          {
            id: 0,
            name: "",
            possession: "unknown",
            proficiency: "unknown",
            source: "self_reported",
          },
        ],
  );
  const [nextSkillId, setNextSkillId] = useState(initial?.skills.length || 1);
  const [pending, setPending] = useState(false);
  const [jurisdiction, setJurisdiction] = useState(
    initial?.preferences.target_jurisdiction ?? "",
  );
  const [error, setError] = useState<ApiError | null>(null);
  const [result, setResult] = useState<ProfileValidationResponse | null>(null);

  const outcome = useRef<HTMLHeadingElement>(null);
  const pendingFocus = useRef(false);
  useEffect(() => {
    if (pendingFocus.current && active && (result || error))
      outcome.current?.focus();
    if (!active || result || error) pendingFocus.current = false;
  }, [active, result, error]);

  function clearStatus() {
    onInvalidate();
    setResult(null);
    setError(null);
  }

  const lines = (value: string) =>
    value
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
  function merge(changes: Additions) {
    const next = { ...context };
    const key = (s: string) =>
      s.normalize("NFKC").trim().replace(/\s+/g, " ").toLowerCase();
    for (const section of sections) {
      const existing = lines(context[section]);
      const seen = new Set(existing.map(key));
      for (const value of changes[section]) {
        if (!seen.has(key(value))) existing.push(value);
        seen.add(key(value));
      }
      if (existing.length > 15)
        throw new Error("Keep at most 15 entries per section.");
      next[section] = existing.join("\n");
    }
    const merged = changes.skills.length
      ? skills.filter((s) => s.name.trim() || s.possession !== "unknown")
      : [...skills];
    let id = nextSkillId;
    for (const skill of changes.skills) {
      if (merged.some((s) => key(s.name) === key(skill.name))) {
        throw new Error(
          "A selected skill already appears in the form or selection. Uncheck its duplicate. Existing answers were kept.",
        );
      }
      merged.push({ ...skill, id: id++ });
    }
    if (merged.length > 50) throw new Error("Keep at most 50 skills.");
    clearStatus();
    setContext(next);
    setSkills(merged);
    setNextSkillId(id);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const form = new FormData(event.currentTarget);
    const text = (key: string) => String(form.get(key) ?? "");
    const profile: StudentProfile = {
      education: {
        level: optionalText(text("level")),
        field_of_study: optionalText(text("field_of_study")),
        stage: text("stage") as StudentProfile["education"]["stage"],
      },
      qualifications: lines(context.qualifications),
      projects: lines(context.projects),
      certifications: lines(context.certifications),
      contexts: choices,
      subjects: splitList(text("subjects")),
      interests: splitList(text("interests")),
      preferred_activities: splitList(text("preferred_activities")),
      goals: splitList(text("goals")),
      skills: skills
        .filter((skill) => skill.name.trim() || skill.possession !== "unknown")
        .map(
          ({
            name,
            possession,
            proficiency,
            source,
            canonical_element_id,
          }) => ({
            name,
            possession,
            proficiency,
            source,
            canonical_element_id,
          }),
        ),
      preferences: {
        work_environments: splitList(text("work_environments")),
        locations: splitList(text("locations")),
        willing_to_relocate: optionalBoolean(text("willing_to_relocate")),
        further_study: optionalBoolean(text("further_study")),
        target_jurisdiction: optionalText(jurisdiction),
      },
    };
    clearStatus();
    pendingFocus.current = true;
    setPending(true);
    try {
      const validated = await validateProfile(profile);
      setResult(validated);
      onValidated(validated.profile.skills);
    } catch (issue) {
      setError(
        issue instanceof ApiError
          ? issue
          : new ApiError("Something went wrong. Please try again."),
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <header className="page-intro">
        <span className="eyebrow">YOUR STUDENT PROFILE</span>
        <h1>Plan your career exploration</h1>
        <p className="intro">
          Add skills manually or confirm suggestions from a résumé. Your
          confirmed skills drive the ranking. Exact O*NET interests and work
          activities can supplement them. To use a field, subject or goal,
          search and confirm its meaning under Review study areas and career
          direction. Free-text education, subjects, goals and résumé notes alone
          do not affect ranking.
        </p>
        <div className="preview-actions">
          <a className="button" href="#career">
            Browse the catalogue
          </a>
        </div>
      </header>
      {active && <ResumeReview merge={merge} disabled={pending} />}
      <div className="profile-layout">
        <form
          ref={form}
          onSubmit={handleSubmit}
          onChange={clearStatus}
          aria-busy={pending}
        >
          <div className="form-card">
            <div className="form-heading">
              <h2>Your student profile</h2>
              <span className="small-muted">All sections optional</span>
            </div>
            <fieldset disabled={pending} className="form-fields">
              <legend className="sr-only">Student profile details</legend>
              <section
                className="form-section"
                aria-labelledby="education-heading"
              >
                <div className="section-heading">
                  <span className="section-number">01</span>
                  <div>
                    <h3 id="education-heading">Your education</h3>
                    <p>
                      Share what you know. You can leave any detail unanswered.
                    </p>
                  </div>
                </div>
                <div className="field-grid">
                  <label>
                    Education level <span className="optional">Optional</span>
                    <input
                      name="level"
                      defaultValue={initial?.education.level ?? ""}
                      maxLength={120}
                      placeholder="e.g. Secondary school, Bachelor’s"
                      autoComplete="off"
                    />
                  </label>
                  <label>
                    Field of study <span className="optional">Optional</span>
                    <input
                      name="field_of_study"
                      defaultValue={initial?.education.field_of_study ?? ""}
                      maxLength={120}
                      placeholder="e.g. Arts, Agriculture — leave blank if undecided"
                      autoComplete="off"
                    />
                  </label>
                  <label className="full-width">
                    Current stage
                    <select
                      name="stage"
                      defaultValue={initial?.education.stage ?? "unknown"}
                    >
                      <option value="unknown">
                        Not answered / not sure yet
                      </option>
                      <option value="studying">Currently studying</option>
                      <option value="completed">Completed my studies</option>
                      <option value="exploring">Exploring what to study</option>
                    </select>
                  </label>
                  <label className="full-width">
                    Subjects studied or currently studying{" "}
                    <span className="optional">Optional</span>
                    <input
                      name="subjects"
                      defaultValue={initial?.subjects.join(", ") ?? ""}
                      placeholder="e.g. Biology, Economics, Literature"
                      aria-describedby="subjects-help"
                    />
                    <span className="field-help" id="subjects-help">
                      Separate subjects with commas. Up to 50, 120 characters
                      each. This describes study exposure, not grades or
                      mastery.
                    </span>
                  </label>
                </div>
              </section>

              <section
                className="form-section"
                aria-labelledby="interests-heading"
              >
                <div className="section-heading">
                  <span className="section-number">02</span>
                  <div>
                    <h3 id="interests-heading">What draws you in?</h3>
                    <p>
                      List specific interests and activities. Project notes
                      alone do not affect the ranking.
                    </p>
                  </div>
                </div>
                <label>
                  Interests <span className="optional">Optional</span>
                  <textarea
                    name="interests"
                    defaultValue={initial?.interests.join(", ") ?? ""}
                    rows={2}
                    placeholder="e.g. Helping people, Sustainable farming, Visual storytelling"
                    aria-describedby="interests-help"
                  />
                  <span className="field-help" id="interests-help">
                    Separate interests with commas or new lines. Up to 50, 120
                    characters each.
                  </span>
                </label>
                <ContextReview
                  items={choices}
                  update={(next) => {
                    setChoices(next);
                    clearStatus();
                  }}
                />
                <details className="exploration-details">
                  <summary>Preferred activities and goals (optional)</summary>
                  <div className="field-grid">
                    <label className="full-width">
                      Activities you enjoy or want to try
                      <textarea
                        name="preferred_activities"
                        defaultValue={
                          initial?.preferred_activities.join(", ") ?? ""
                        }
                        rows={2}
                        placeholder="e.g. Making things, Working with animals"
                        aria-describedby="exploration-help"
                      />
                    </label>
                    <label className="full-width">
                      What would you like to explore or work towards?
                      <textarea
                        name="goals"
                        defaultValue={initial?.goals.join(", ") ?? ""}
                        rows={2}
                        placeholder="e.g. Explore study options, Learn a practical skill"
                        aria-describedby="exploration-help"
                      />
                    </label>
                    <p id="exploration-help" className="field-help full-width">
                      Separate entries with commas or new lines. Up to 50 per
                      field, 120 characters each. These are your preferences,
                      not an aptitude assessment.
                    </p>
                  </div>
                </details>
                <details
                  className="career-group profile-context"
                  open={
                    sections.some((field) => context[field].length > 0) ||
                    undefined
                  }
                >
                  <summary>Qualifications, projects and certifications</summary>
                  <p className="field-help">
                    Optional self-reports for your profile. Add one per line, up
                    to 15 per section and 120 characters each. These entries do
                    not establish skills or affect ranking. Enter studied
                    subjects above separately.
                  </p>
                  {sections.map((field) => (
                    <label key={field}>
                      {field[0].toUpperCase() + field.slice(1)}
                      <textarea
                        name={field}
                        rows={2}
                        value={context[field]}
                        onChange={(e) =>
                          setContext({ ...context, [field]: e.target.value })
                        }
                      />
                    </label>
                  ))}
                </details>
                <div className="skills-heading">
                  <h4>
                    Skills <span className="optional">Optional</span>
                  </h4>
                  <span className="small-muted">Your own assessment</span>
                </div>
                <p className="field-help" id="skills-help">
                  Confirm at least one supported skill for career matches. A
                  skill you leave out stays unknown. “I do not have this skill”
                  is different from “Not sure.”
                </p>
                {skills.map((skill, index) => (
                  <div className="skill-row" key={skill.id}>
                    <label className="skill-name">
                      Skill {index + 1}
                      <input
                        maxLength={120}
                        required={skill.possession !== "unknown"}
                        value={skill.name}
                        aria-describedby="skills-help"
                        placeholder="e.g. Programming or Writing"
                        onChange={(event) =>
                          setSkills(
                            skills.map((item) =>
                              item.id === skill.id
                                ? {
                                    ...item,
                                    name: event.target.value,
                                    source: "self_reported",
                                    canonical_element_id: undefined,
                                  }
                                : item,
                            ),
                          )
                        }
                      />
                    </label>
                    <label className="skill-possession">
                      Do you have this skill?
                      <select
                        aria-label={`Skill ${index + 1}: do you have this skill?`}
                        value={skill.possession}
                        onChange={(event) => {
                          const possession = event.target
                            .value as SkillPossession;
                          setSkills((current) =>
                            current.map((item) =>
                              item.id === skill.id
                                ? {
                                    ...item,
                                    possession,
                                    proficiency:
                                      possession === "has_skill"
                                        ? item.proficiency
                                        : "unknown",
                                  }
                                : item,
                            ),
                          );
                        }}
                      >
                        <option value="unknown">Not sure / not answered</option>
                        <option value="has_skill">I have this skill</option>
                        <option value="does_not_have_skill">
                          I do not have this skill
                        </option>
                      </select>
                    </label>
                    <label className="skill-proficiency">
                      Your comfort level{" "}
                      <span className="optional">Optional</span>
                      <select
                        aria-label={`Skill ${index + 1}: comfort level`}
                        disabled={skill.possession !== "has_skill"}
                        aria-describedby={`proficiency-help-${skill.id}`}
                        value={skill.proficiency}
                        onChange={(event) =>
                          setSkills(
                            skills.map((item) =>
                              item.id === skill.id
                                ? {
                                    ...item,
                                    proficiency: event.target
                                      .value as Proficiency,
                                  }
                                : item,
                            ),
                          )
                        }
                      >
                        <option value="unknown">
                          Not rated / not sure yet
                        </option>
                        <option value="beginner">Beginner</option>
                        <option value="intermediate">Intermediate</option>
                        <option value="advanced">Advanced</option>
                      </select>
                    </label>
                    <p
                      className="field-help skill-rating-help"
                      id={`proficiency-help-${skill.id}`}
                    >
                      {skill.source === "resume_self_reported" && (
                        <strong>Résumé · self-reported. </strong>
                      )}
                      Rate only a skill you say you have. Your own rating is
                      optional, not independently verified. Changing to “No” or
                      “Not sure” clears it.
                      {skill.name.trim() && (
                        <ConceptReview
                          key={skill.name}
                          text={skill.name}
                          choose={(choice) => {
                            clearStatus();
                            setSkills((current) =>
                              current.map((item) =>
                                item.id === skill.id
                                  ? {
                                      ...item,
                                      name: choice.name,
                                      canonical_element_id: choice.element_id,
                                      possession: "unknown",
                                      proficiency: "unknown",
                                    }
                                  : item,
                              ),
                            );
                          }}
                        />
                      )}
                    </p>
                    <button
                      type="button"
                      className="remove-skill"
                      aria-label={`Remove skill ${index + 1}`}
                      onClick={() => {
                        clearStatus();
                        setSkills(
                          skills.filter((item) => item.id !== skill.id),
                        );
                      }}
                    >
                      <Icon name="close" size={16} />
                    </button>
                  </div>
                ))}
                <button
                  type="button"
                  className="text-button"
                  disabled={skills.length >= 50}
                  onClick={() => {
                    clearStatus();
                    setSkills([
                      ...skills,
                      {
                        id: nextSkillId,
                        source: "self_reported",
                        name: "",
                        possession: "unknown",
                        proficiency: "unknown",
                      },
                    ]);
                    setNextSkillId(nextSkillId + 1);
                  }}
                >
                  + Add a skill
                </button>
              </section>

              <section
                className="form-section"
                aria-labelledby="preferences-heading"
              >
                <div className="section-heading">
                  <span className="section-number">03</span>
                  <div>
                    <h3 id="preferences-heading">Room for your preferences</h3>
                    <p>
                      Everything here is optional. It’s okay to be undecided.
                    </p>
                  </div>
                </div>
                <div className="field-grid">
                  <label className="full-width">
                    Country or region for pathway guidance
                    <input
                      name="target_jurisdiction"
                      maxLength={120}
                      value={jurisdiction}
                      onChange={(event) => setJurisdiction(event.target.value)}
                      placeholder="Leave blank if undecided"
                      aria-describedby="jurisdiction-help"
                    />
                  </label>
                  <div className="full-width jurisdiction-suggestion">
                    <p id="jurisdiction-help" className="field-help">
                      India is suggested for this early version. Choose it, type
                      another country or region, or leave this unanswered. This
                      is about where you want to explore pathways, not your
                      citizenship or current location.
                    </p>
                    <button
                      type="button"
                      className="text-button"
                      onClick={() => {
                        clearStatus();
                        setJurisdiction("India");
                      }}
                    >
                      Use India
                    </button>
                  </div>
                  <label className="full-width">
                    Work environments
                    <input
                      name="work_environments"
                      defaultValue={
                        initial?.preferences.work_environments.join(", ") ?? ""
                      }
                      placeholder="e.g. Outdoors, A studio, A laboratory"
                      aria-describedby="preferences-help"
                    />
                  </label>
                  <label className="full-width">
                    Preferred locations
                    <input
                      name="locations"
                      defaultValue={
                        initial?.preferences.locations.join(", ") ?? ""
                      }
                      placeholder="Cities, regions, or countries you would consider"
                      aria-describedby="preferences-help"
                    />
                  </label>
                  <p id="preferences-help" className="field-help full-width">
                    Separate entries with commas. Up to 30 per field, 120
                    characters each.
                  </p>
                  <label>
                    Open to relocating?
                    <select
                      name="willing_to_relocate"
                      defaultValue={
                        initial?.preferences.willing_to_relocate == null
                          ? ""
                          : initial.preferences.willing_to_relocate
                            ? "yes"
                            : "no"
                      }
                    >
                      <option value="">Not sure yet</option>
                      <option value="yes">Yes</option>
                      <option value="no">No</option>
                    </select>
                  </label>
                  <label>
                    Open to further study?
                    <select
                      name="further_study"
                      defaultValue={
                        initial?.preferences.further_study == null
                          ? ""
                          : initial.preferences.further_study
                            ? "yes"
                            : "no"
                      }
                    >
                      <option value="">Not sure yet</option>
                      <option value="yes">Yes</option>
                      <option value="no">No</option>
                    </select>
                  </label>
                </div>
              </section>
            </fieldset>
            <div className="submit-section">
              <p>
                Ready to check your profile?
                <span>
                  This step validates your entries. It does not save them.
                </span>
              </p>
              <button
                className="button primary"
                type="submit"
                disabled={pending}
              >
                {pending ? (
                  <>
                    <span className="spinner" /> Validating…
                  </>
                ) : (
                  <>
                    Validate profile <Icon name="arrow" size={18} />
                  </>
                )}
              </button>
            </div>
          </div>
          <div aria-live="polite" aria-atomic="true" className="status-region">
            {pending ? (
              <p className="loading-text" role="status">
                Checking your profile with the validation service…
              </p>
            ) : null}
            {result ? (
              <section className="success-panel" role="status">
                <div className="success-heading">
                  <Icon name="check" />
                  <h2 ref={outcome} tabIndex={-1}>
                    Profile validated
                  </h2>
                </div>
                <p>
                  Validation alone does not save changes or generate
                  recommendations.
                </p>
                <Save
                  path="profile"
                  body={result.profile}
                  label="Save profile"
                />
                <details>
                  <summary>Review validated profile</summary>
                  <dl className="profile-summary">
                    <div>
                      <dt>Education</dt>
                      <dd>
                        {result.profile.education.level ?? "Level not provided"}{" "}
                        ·{" "}
                        {result.profile.education.field_of_study ??
                          "Field not provided"}{" "}
                        · {stageLabels[result.profile.education.stage]}
                      </dd>
                    </div>
                    {sections.map(
                      (field) =>
                        result.profile[field]?.length > 0 && (
                          <div key={field}>
                            <dt>{field[0].toUpperCase() + field.slice(1)}</dt>
                            <dd>{result.profile[field].join("; ")}</dd>
                          </div>
                        ),
                    )}
                    <div>
                      <dt>Subjects</dt>
                      <dd>
                        {result.profile.subjects.join(", ") || "Not provided"}
                      </dd>
                    </div>
                    <div>
                      <dt>Interests</dt>
                      <dd>
                        {result.profile.interests.join(", ") || "Not provided"}
                      </dd>
                    </div>
                    <div>
                      <dt>Activities</dt>
                      <dd>
                        {result.profile.preferred_activities.join(", ") ||
                          "Not provided"}
                      </dd>
                    </div>
                    <div>
                      <dt>Goals</dt>
                      <dd>
                        {result.profile.goals.join(", ") || "Not provided"}
                      </dd>
                    </div>
                    <div>
                      <dt>Skills</dt>
                      <dd>
                        {result.profile.skills
                          .map(
                            (skill) =>
                              `${skill.name}: ${possessionLabels[skill.possession]} (${skill.proficiency === "unknown" ? "proficiency not rated" : skill.proficiency}; ${skill.source === "resume_self_reported" ? "résumé · " : ""}self-reported)`,
                          )
                          .join("; ") ||
                          "Not provided — no skill absence inferred"}
                      </dd>
                    </div>
                    <div>
                      <dt>Environments</dt>
                      <dd>
                        {result.profile.preferences.work_environments.join(
                          ", ",
                        ) || "Not provided"}
                      </dd>
                    </div>
                    <div>
                      <dt>Locations</dt>
                      <dd>
                        {result.profile.preferences.locations.join(", ") ||
                          "Not provided"}
                      </dd>
                    </div>
                    <div>
                      <dt>Pathway location</dt>
                      <dd>
                        {result.profile.preferences.target_jurisdiction ??
                          "Not provided"}
                      </dd>
                    </div>
                    <div>
                      <dt>Relocation</dt>
                      <dd>
                        {result.profile.preferences.willing_to_relocate === null
                          ? "Not sure yet"
                          : result.profile.preferences.willing_to_relocate
                            ? "Yes"
                            : "No"}
                      </dd>
                    </div>
                    <div>
                      <dt>Further study</dt>
                      <dd>
                        {result.profile.preferences.further_study === null
                          ? "Not sure yet"
                          : result.profile.preferences.further_study
                            ? "Yes"
                            : "No"}
                      </dd>
                    </div>
                  </dl>
                </details>
                <button
                  type="button"
                  className="button primary profile-matches"
                  onClick={() => onExplore(result.profile, answers)}
                >
                  Find career matches
                </button>
              </section>
            ) : null}
          </div>
          {error ? (
            <div className="error-panel" role="alert">
              <h2 ref={outcome} tabIndex={-1}>
                We couldn’t validate your profile
              </h2>
              <p>{error.message}</p>
              {error.fields.length ? (
                <ul>
                  {error.fields.map((issue, index) => (
                    <li key={`${issue.field}-${index}`}>
                      <strong>{issue.field}:</strong> {issue.message}
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
          ) : null}
          <p className="privacy-note">
            No name, email, résumé, or work experience needed. Entries stay in
            memory unless you consent and save them. Validation, career
            exploration and skill comparison use the project backend. Optional
            Gemini explanations require separate consent on the results page.
            Refreshing clears unsaved entries.
          </p>
        </form>

        <aside className="profile-aside" aria-label="About this project">
          <div className="journey-card">
            <span className="eyebrow">YOUR NEXT STEPS</span>
            <h2>From skills to a plan</h2>
            <p>
              Start with a skill you have. Confirm the intended concept before
              exploring your CC-SK4 matches.
            </p>
            <ul className="future-list">
              <li>
                <span>01</span> Review your profile
              </li>
              <li>
                <span>02</span> Explore evidence for matches
              </li>
              <li>
                <span>03</span> Compare skills and plan study
              </li>
            </ul>
          </div>
          <div className="scope-note">
            <span className="small-dot" />
            <div>
              <h3>Planning your next step</h3>
              <p>
                Choose a career to compare skills and build a learning plan.
                Resource coverage varies by skill.
              </p>
            </div>
          </div>
        </aside>
      </div>
      <details className="career-group research-only">
        <summary>Historical research · academic questionnaire</summary>
        <section
          className="career-group research academic-entry"
          aria-labelledby="questionnaire-title"
        >
          <span className="eyebrow">OPTIONAL · EXPERIMENTAL</span>
          <h2 id="questionnaire-title" tabIndex={-1}>
            Academic questionnaire
          </h2>
          <p>
            Only for Research comparisons on the results page. Complete 60
            prompts to compare predicted interest within a 48-occupation panel.
            These original prompts follow SCIBS scoring conventions and have not
            been validated as an assessment.
          </p>
          <p className="field-help">
            Answers stay in this tab until cleared or reloaded and go to the
            local backend for prediction and related checks. Saved profiles,
            history and Gemini exclude answers. Saving a prediction records its
            score and position.
          </p>
          <Academic
            answers={answers}
            busy={pending}
            update={(next) => {
              onInvalidate(true);
              setAnswers(next);
            }}
          />
          <div className="question-finish">
            <strong role="status">
              {count === 60
                ? "All six domains complete"
                : 60 - count + " answers remaining"}
            </strong>
            {result && count < 60 && (
              <button
                type="button"
                disabled={pending}
                onClick={() => onExplore(result.profile, answers)}
              >
                Use profile only
              </button>
            )}
            {result ? (
              <button
                type="button"
                className="lab-run explore-action"
                disabled={count !== 60 || pending}
                onClick={() => onExplore(result.profile, answers)}
              >
                Continue to results
              </button>
            ) : (
              <button
                type="button"
                className="lab-run"
                disabled={pending}
                onClick={() => form.current?.requestSubmit()}
              >
                Validate profile to continue
              </button>
            )}
          </div>
        </section>
      </details>
    </>
  );
}
