import { UpcomingPage } from "../components/UpcomingPage";

export function ResultsPage() {
  return (
    <UpcomingPage
      title="Career possibilities"
      description="Explore directions supported by evidence, with the reasoning behind each match."
      requirements={[
        "Review catalogue coverage and agree how student interests map to occupations.",
        "Build and evaluate a transparent ranking baseline.",
        "Retrieve attributable evidence before generating explanations.",
      ]}
    />
  );
}
