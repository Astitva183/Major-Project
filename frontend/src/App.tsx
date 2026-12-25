import { useEffect, useState } from "react";
import { DashboardPage } from "./pages/DashboardPage";
import { Icon } from "./components/Icon";
import { CareerBrowsePage } from "./pages/CareerBrowsePage";
import { LearningPlanPage } from "./pages/LearningPlanPage";
import { ProfilePage } from "./pages/ProfilePage";
import { SkillResults } from "./pages/SkillResults";
import type { StudentProfile } from "./api/types";

import { HomePage } from "./pages/HomePage";

const navigation = [
  { id: "home", label: "Home" },
  { id: "profile", label: "My skills" },
  { id: "results", label: "My matches" },
  { id: "career", label: "Browse careers" },
  { id: "learning-plan", label: "Learning plan" },
  { id: "dashboard", label: "My account" },
] as const;
const readPage = () => window.location.hash.slice(1) || "home";

export default function App() {
  const [page, setPage] = useState(readPage);
  const [previewProfile, setPreviewProfile] = useState<StudentProfile | null>(
    null,
  );
  const [validatedSkills, setValidatedSkills] = useState<
    StudentProfile["skills"]
  >([]);
  const [draft, setDraft] = useState<{
    profile: StudentProfile;
    version: number;
  } | null>(null);
  const [exploration, setExploration] = useState(0);
  function explore(profile: StudentProfile) {
    setExploration((n) => n + 1);
    // These free-text notes are for validation and optional owner storage only.
    setPreviewProfile({
      ...profile,
      qualifications: [],
      projects: [],
      certifications: [],
    });
    window.location.hash = "#results";
  }
  useEffect(() => {
    const navigate = () => {
      setPage(readPage());
      document.getElementById("main-content")?.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
  const section = /^career(?:[/?]|$)/.test(page)
    ? "career"
    : page.startsWith("learning-plan/")
      ? "learning-plan"
      : page;
  const current = navigation.find((item) => item.id === section);
  useEffect(() => {
    document.title = `Career Compass · ${current?.label ?? "Page not found"}`;
  }, [current]);

  return (
    <div className="app-shell">
      <a
        className="skip-link"
        href="#main-content"
        onClick={(event) => {
          event.preventDefault();
          document.getElementById("main-content")?.focus();
        }}
      >
        Skip to content
      </a>
      <header className="site-header">
        <div className="site-bar">
          <a href="#home" className="wordmark">
            <Icon name="compass" size={32} />
            Career Compass
          </a>
          <nav aria-label="Main navigation">
            {navigation
              .filter((item) => item.id !== "home")
              .map((item) => (
                <a
                  key={item.id}
                  href={`#${item.id}`}
                  aria-current={section === item.id ? "page" : undefined}
                >
                  {item.id === "dashboard" && <Icon name="profile" size={17} />}
                  {item.label}
                </a>
              ))}
          </nav>
        </div>
      </header>
      <div className="main-shell">
        <main id="main-content" tabIndex={-1}>
          {page === "home" && <HomePage hasMatches={!!previewProfile} />}
          <div hidden={page !== "profile"}>
            <ProfilePage
              key={draft?.version ?? 0}
              initial={draft?.profile}
              active={page === "profile"}
              onExplore={explore}
              onValidated={setValidatedSkills}
              onInvalidate={(keepSkills) => {
                setPreviewProfile(null);
                if (!keepSkills) setValidatedSkills([]);
              }}
            />
          </div>
          <div hidden={page !== "results"}>
            <SkillResults key={exploration} profile={previewProfile} />
          </div>
          {section === "career" ? (
            <CareerBrowsePage route={page} skills={validatedSkills} />
          ) : null}
          {section === "learning-plan" ? (
            <LearningPlanPage
              key={page}
              code={page.split("/")[1]}
              skills={validatedSkills}
            />
          ) : null}
          {page === "dashboard" && (
            <DashboardPage
              edit={(profile) => {
                setPreviewProfile(null);
                setValidatedSkills([]);
                setDraft({ profile, version: Date.now() });
                location.hash = "#profile";
              }}
            />
          )}
          {!current ? (
            <section className="upcoming-page">
              <h1>Page not found</h1>
              <a href="#profile">Return to your student profile</a>
            </section>
          ) : null}
        </main>
        <footer className="page-footer">
          <span>Career Compass</span>
          <span>Occupational information from O*NET · United States</span>
        </footer>
      </div>
    </div>
  );
}
