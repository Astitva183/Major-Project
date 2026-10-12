import { Icon } from "./Icon";

export function UpcomingPage({
  title,
  description,
  requirements,
}: {
  title: string;
  description: string;
  requirements: string[];
}) {
  return (
    <section className="upcoming-page" aria-labelledby="upcoming-title">
      <span className="eyebrow">THE NEXT CHAPTER</span>
      <h1 id="upcoming-title">{title}</h1>
      <p className="intro">{description}</p>
      <div className="upcoming-card">
        <span className="upcoming-icon">
          <Icon name="compass" size={40} />
        </span>
        <span className="badge">Upcoming</span>
        <h2>This part of your journey is still being built.</h2>
        <p>
          The current version validates your student profile and lets you browse
          sourced occupation information, with an initial exploration preview.
          Learning plans are not available yet.
        </p>
        <h3>Before this page can become available</h3>
        <ul>
          {requirements.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
        <a className="button primary" href="#profile">
          Back to your profile <Icon name="arrow" />
        </a>
      </div>
    </section>
  );
}
