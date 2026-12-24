import { lazy, Suspense, useEffect, useState } from "react";
import { DashboardPage } from "./pages/DashboardPage";
import { Icon } from "./components/Icon";
import { CareerBrowsePage } from "./pages/CareerBrowsePage";
import { LearningPlanPage } from "./pages/LearningPlanPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ResultsPage } from "./pages/ResultsPage";
import type { StudentProfile } from "./api/types";

import { HomePage } from "./pages/HomePage";

const Research = lazy(() => import("./pages/Research"));

const navigation = [
  { id: "home", label: "Home", icon: "compass" },
  { id: "profile", label: "Your profile", icon: "profile" },
  {
    id: "results",
    label: "Career exploration",
    icon: "results",
  },
  { id: "career", label: "Browse careers", icon: "career" },
  {
    id: "learning-plan",
    label: "Learning plan",
    icon: "plan",
  },
  { id: "dashboard", label: "Dashboard", icon: "profile" },
  { id: "research", label: "Research lab", icon: "results" },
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
  const [answers, setAnswers] = useState<number[]>([]);
  const [exploration, setExploration] = useState(0);
  function explore(profile: StudentProfile, values: number[]) {
    setExploration((n) => n + 1);
    setAnswers(values);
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
      <aside className="sidebar">
        <a href="#home" className="brand">
          <span className="brand-symbol">
            <Icon name="compass" size={26} />
          </span>
          <span>
            Career<span className="brand-light">Compass</span>
          </span>
        </a>
        <p className="nav-label">YOUR EXPLORATION</p>
        <nav aria-label="Main navigation">
          {navigation.map((item) => (
            <a
              key={item.id}
              href={`#${item.id}`}
              className={`nav-item ${section === item.id ? "active" : ""}`}
              aria-current={section === item.id ? "page" : undefined}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>
              {section === item.id && <span className="active-dot" />}
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="foundation-pill">
            <span /> Research project
          </div>
          <p>
            A clearer direction.
            <br />
            An informed next step.
          </p>
          <span className="sidebar-version">STUDENT EDITION</span>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Your exploration</span>
            <span className="breadcrumb-separator">/</span>
            <span>{current?.label ?? "Not found"}</span>
          </div>
          <span className="student-label">
            <span className="small-dot" /> Made for students
          </span>
        </header>
        <main id="main-content" tabIndex={-1}>
          {page === "home" && <HomePage />}
          {page === "research" && (
            <Suspense fallback={<p role="status">Opening research lab…</p>}>
              <Research />
            </Suspense>
          )}
          <div hidden={page !== "profile"}>
            <ProfilePage
              key={draft?.version ?? 0}
              initial={draft?.profile}
              active={page === "profile"}
              onExplore={explore}
              onValidated={setValidatedSkills}
              onInvalidate={() => {
                setPreviewProfile(null);
                setAnswers([]);
                setValidatedSkills([]);
              }}
            />
          </div>
          <div hidden={page !== "results"}>
            <ResultsPage
              key={exploration}
              profile={previewProfile}
              answers={answers}
            />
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
                setAnswers([]);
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
          <span>Explainable guidance. Informed choices.</span>
        </footer>
      </div>
    </div>
  );
}
