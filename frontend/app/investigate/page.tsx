import InvestigationForm from "@/components/investigate/InvestigationForm";
import StepShell from "@/components/StepShell";

export default function InvestigatePage() {
  return (
    <StepShell
      step="input"
      eyebrow="Step 1 · Input"
      title="What did you come across?"
      subtitle="Paste a post, link or message — or upload a screenshot. SourceTrail will extract the claim and begin the investigation."
    >
      <InvestigationForm />
    </StepShell>
  );
}
