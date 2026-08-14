import InvestigationForm from "@/components/investigate/InvestigationForm";
import PageTransition from "@/components/PageTransition";
import StepShell from "@/components/StepShell";

export default function InvestigatePage() {
  return (
    <PageTransition>
      <StepShell
        step="input"
        eyebrow="Step 1 · Input"
        title="What did you come across?"
        subtitle="A screenshot, image, link or claim. SourceTrail reads the content, extracts the claim, and starts the trail."
      >
        <InvestigationForm />
      </StepShell>
    </PageTransition>
  );
}
