import InvestigationProgress from "@/components/investigation/InvestigationProgress";
import StepShell from "@/components/StepShell";

export default function ProgressPage() {
  return (
    <StepShell
      step="progress"
      eyebrow="Step 3 · Investigation"
      title="Investigating…"
      subtitle="SourceTrail is running multiple checks. Watch each step complete below."
    >
      <InvestigationProgress />
    </StepShell>
  );
}
