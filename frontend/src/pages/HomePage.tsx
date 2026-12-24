import { Icon } from "../components/Icon";

const steps = [
  [
    "profile",
    "Start with an interest",
    "Complete 60 academic prompts for an experimental ranking of 48 occupations. A résumé is optional.",
  ],
  [
    "results",
    "Check the evidence",
    "Compare predicted interests with public O*NET facts. Browse the full catalogue without the questionnaire.",
  ],
  [
    "plan",
    "Choose a learning goal",
    "Compare skills, then build a roadmap from reviewed resources where available.",
  ],
] as const;

export function HomePage() {
  return (
    <section className="home">
      <header className="welcome">
        <div>
          <span className="eyebrow">UNDERGRADUATE CAREER GUIDE</span>
          <h1>Where could your interests take you?</h1>
          <p>
            Explore careers across disciplines, review occupational evidence and
            decide what to learn next.
          </p>
          <div className="preview-actions">
            <a className="button primary" href="#profile">
              Start with my profile <Icon name="arrow" />
            </a>
            <a className="button" href="#career">
              Browse careers
            </a>
          </div>
          <small>Explore without an account. Save only when you choose.</small>
        </div>
        <svg viewBox="0 0 320 320" aria-hidden="true" fill="none">
          <circle
            cx="160"
            cy="160"
            r="150"
            stroke="#b0d4cb"
            strokeDasharray="4 6"
          />
          <circle cx="160" cy="160" r="128" stroke="#80b7a9" fill="#fafdf9" />
          <circle
            cx="160"
            cy="160"
            r="115"
            stroke="#498878"
            strokeWidth="9"
            strokeDasharray="1 11"
          />
          <path
            d="M160 56V264M56 160H264M86 86L234 234M86 234L234 86"
            stroke="#d2e4df"
          />
          <g transform="rotate(32 160 160)">
            <path d="M160 49L192 160H128Z" fill="#14796b" />
            <path d="M160 271L192 160H128Z" fill="#193e51" />
            <path d="M160 49L192 160L160 271Z" fill="white" opacity=".22" />
          </g>
          <circle
            cx="160"
            cy="160"
            r="13"
            fill="#fff"
            stroke="#193e51"
            strokeWidth="5"
          />
          <circle cx="85" cy="30" r="8" fill="#da884b" />
        </svg>
      </header>
      <h2>How it works</h2>
      <ol>
        {steps.map(([icon, title, copy]) => (
          <li key={icon}>
            <Icon name={icon} size={26} />
            <h3>{title}</h3>
            <p>{copy}</p>
          </li>
        ))}
      </ol>
      <p className="career-state">
        Use these suggestions to explore options. O*NET describes US
        occupations. Check local qualifications and licensing separately.
      </p>
    </section>
  );
}
