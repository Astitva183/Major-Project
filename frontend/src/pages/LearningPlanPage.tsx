import { UpcomingPage } from "../components/UpcomingPage";

export function LearningPlanPage() {
  return (
    <UpcomingPage
      title="Your next steps"
      description="Turn an informed career choice into a practical path for learning."
      requirements={[
        "Identify evidence-backed learning needs for a selected career.",
        "Verify learning resource links, providers, and prerequisites.",
        "Match resources to student preferences and educational context.",
      ]}
    />
  );
}
