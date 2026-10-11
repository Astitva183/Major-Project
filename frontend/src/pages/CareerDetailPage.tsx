import { UpcomingPage } from "../components/UpcomingPage";

export function CareerDetailPage() {
  return (
    <UpcomingPage
      title="The bigger picture"
      description="Understand a career’s skills, educational prerequisites, and supporting sources."
      requirements={[
        "Create verified occupation and skill relationships.",
        "Distinguish assessed skill gaps from information we do not know.",
        "Validate prerequisites against relevant sources and jurisdictions.",
      ]}
    />
  );
}
