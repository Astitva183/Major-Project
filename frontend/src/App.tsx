import { useEffect, useState } from "react";
import { Icon } from "./components/Icon";
import { CareerDetailPage } from "./pages/CareerDetailPage";
import { LearningPlanPage } from "./pages/LearningPlanPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ResultsPage } from "./pages/ResultsPage";

const navigation = [
  { id: "profile", label: "Your profile", icon: "profile", upcoming: false },
  { id: "results", label: "Career results", icon: "results", upcoming: true },
  { id: "career", label: "Career details", icon: "career", upcoming: true },
  { id: "learning-plan", label: "Learning plan", icon: "plan", upcoming: true },
] as const;
const readPage = () => window.location.hash.slice(1) || "profile";

export default function App() {
  const [page, setPage] = useState(readPage);
  useEffect(() => {
    const navigate = () => {
      setPage(readPage());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
  const current = navigation.find((item) => item.id === page);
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
        <a href="#profile" className="brand">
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
              className={`nav-item ${page === item.id ? "active" : ""}`}
              aria-current={page === item.id ? "page" : undefined}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>
              {item.upcoming ? (
                <span className="nav-soon">Soon</span>
              ) : (
                <span className="active-dot" />
              )}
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
          <span className="sidebar-version">FOUNDATION · v0.1</span>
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
          <div hidden={page !== "profile"}>
            <ProfilePage />
          </div>
          {page === "results" ? <ResultsPage /> : null}
          {page === "career" ? <CareerDetailPage /> : null}
          {page === "learning-plan" ? <LearningPlanPage /> : null}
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
