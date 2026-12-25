import { Icon } from "../components/Icon";

const steps = [
  [
    "profile",
    "Start with your skills",
    "Type a skill or review a résumé. You decide which skills to include.",
  ],
  [
    "career",
    "Explore your matches",
    "See what people do in each role and which of your skills show up in the work.",
  ],
  [
    "plan",
    "Pick a learning goal",
    "Choose a skill to practise and find resources that fit your schedule.",
  ],
] as const;

export function HomePage({ hasMatches }: { hasMatches: boolean }) {
  return (
    <section className="home">
      <header className="welcome">
        <div>
          <span className="eyebrow">CAREER GUIDE FOR STUDENTS</span>
          <h1>
            Where could your <em>skills</em> take you?
          </h1>
          <p>
            Explore careers connected to what you can already do, then decide
            what to learn next.
          </p>
          <div className="preview-actions">
            <a
              className="button primary"
              href={hasMatches ? "#results" : "#profile"}
            >
              {hasMatches ? "Return to my matches" : "Find my matches"}{" "}
              <Icon name="arrow" />
            </a>
            <a className="button" href="#career">
              Browse careers
            </a>
          </div>
          <small>No account, résumé or work experience required.</small>
        </div>
        <svg viewBox="0 0 500 420" aria-hidden="true" fill="none">
          <defs>
            <clipPath id="landscape">
              <path d="M36 400V215a214 207 0 0 1 428 0V400Z" />
            </clipPath>
            <g id="pine">
              <path d="M0 0v-26" stroke="#153e39" strokeWidth="4" />
              <path d="M0-90-21-34h9l-18 22h60L12-34h9Z" fill="#15574b" />
            </g>
          </defs>
          <g clipPath="url(#landscape)">
            <path fill="#bce2d9" d="M0 0h500v420H0z" />
            <circle cx="295" cy="136" r="67" fill="#ffb15e" />
            <path
              fill="#fff8e6"
              d="M48 124q15-17 33-15c10-42 67-45 76-2q29-7 45 17ZM356 161q6-14 32-14c8-27 41-30 53-4l35 18Z"
            />
            <path
              fill="#65ada2"
              d="M0 256 150 144l70 66 85-54 195 118v132H0Z"
            />
            <path
              fill="#378576"
              d="m0 224 78-46 108 72 180-123 134 129v156H0z"
            />
            <path fill="#94c89d" d="M0 287Q275 166 500 264v160H0Z" />
            <path fill="#448e68" d="M0 239Q190 252 500 385v40H0Z" />
            <path fill="#216455" d="M0 423q184-171 500-151v151Z" />
            <path
              fill="#ffe9ae"
              d="M256 216c-132 23 141 35 69 66S167 350 296 410H150c-67-76 82-112 151-131s-183-49-45-63Z"
            />
            <use href="#pine" transform="translate(83 324) scale(1.65)" />
            <use href="#pine" transform="translate(131 300) scale(.8)" />
            <use href="#pine" transform="translate(430 334) scale(1.25)" />
            <path
              fill="#123f3b"
              d="M0 295q54 0 142 106H0Zm500 10q-95-3-155 105h155Z"
            />
          </g>
          <path d="M255 219v-91" stroke="#183e39" strokeWidth="5" />
          <path
            fill="#e65b36"
            d="M257 128q15-5 32 1t27 0l-7 18 7 11q-14 6-30 0t-29-1Z"
          />
          <path
            stroke="#183e39"
            strokeWidth="3"
            strokeLinecap="round"
            d="M175 68q10-1 16 8 4-11 15-14m-1 30q7-2 12 4 3-7 10-9"
          />
        </svg>
      </header>
      <h2>How it works</h2>
      <ol>
        {steps.map(([icon, title, copy], index) => (
          <li key={icon}>
            <Icon name={icon} size={26} />
            <span aria-hidden="true">0{index + 1}</span>
            <h3>{title}</h3>
            <p>{copy}</p>
          </li>
        ))}
      </ol>
      <p className="home-note">
        Suggestions are for exploration. O*NET describes US occupations. Check
        qualifications and licensing where you plan to work.
      </p>
    </section>
  );
}
