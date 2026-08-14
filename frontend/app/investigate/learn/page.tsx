"use client";

import StepShell from "@/components/StepShell";
import EmptyInvestigation from "@/components/investigate/EmptyInvestigation";
import Cta from "@/components/ui/Cta";
import { useInvestigation } from "@/lib/useInvestigation";
import { getGuidanceShape } from "@/lib/guidance";

const nextTimeLead = {
  changed:
    "Before sharing media that moves you, take a breath and check where it came from:",
  consistent:
    "Before you rely on a claim you feel strongly about, check the claim itself:",
  insufficient:
    "Before you pass something on you cannot place, find where it first appeared:",
} as const;

export default function LearnPage() {
  const investigation = useInvestigation();
  if (!investigation) return <EmptyInvestigation />;
  const guidance = investigation.guidance;
  const shape = getGuidanceShape(investigation);

  return (
    <StepShell
      step="learn"
      eyebrow="Learn"
      title="What did you learn?"
      subtitle="SourceTrail doesn't want you to depend on it. Every investigation hands you a question to ask and steps you can reuse yourself."
      footer={
        <>
          <Cta href="/investigate/your-part" variant="ghost">
            ← Back
          </Cta>
          <Cta href="/investigate/share">
            Share what you checked
            <span aria-hidden="true">→</span>
          </Cta>
        </>
      }
    >
      <div className="space-y-5">
        {/* ASK YOURSELF */}
        <div className="rounded-2xl border border-line bg-surface-2 p-6">
          <h2 className="text-xs font-bold uppercase tracking-widest text-warning">
            Ask yourself…
          </h2>
          <p className="mt-3 text-xl font-semibold leading-snug">
            {guidance.guidedQuestion}
          </p>
        </div>

        {/* WHAT YOU LEARNED */}
        <div className="rounded-2xl border border-line bg-surface p-6">
          <h2 className="text-xs font-bold uppercase tracking-widest text-muted">
            What you learned
          </h2>
          <ul className="mt-4 space-y-3">
            {guidance.statements.map((statement, i) => (
              <li key={i} className="flex items-start gap-3">
                <span className="mt-1 text-sm" aria-hidden="true">
                  ✓
                </span>
                <p className="text-sm font-medium leading-relaxed text-foreground">
                  {statement.text}
                </p>
              </li>
            ))}
          </ul>
        </div>

        {/* TRY THIS NEXT TIME */}
        <div className="rounded-2xl border border-warning/30 bg-warning/10 p-6">
          <h2 className="text-xs font-bold uppercase tracking-widest text-warning">
            Try this next time
          </h2>
          <p className="mt-3 text-sm font-semibold leading-relaxed text-foreground">
            {nextTimeLead[shape]}
          </p>
          <ol className="mt-3 space-y-2.5">
            {guidance.actions.map((action, i) => (
              <li key={i} className="flex items-start gap-3">
                <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-warning text-xs font-bold text-background">
                  {i + 1}
                </span>
                <span className="text-sm font-medium leading-relaxed text-foreground">
                  {action}
                </span>
              </li>
            ))}
          </ol>
        </div>

        {/* TECHNIQUES */}
        <div className="rounded-2xl border border-line bg-surface p-6">
          <h2 className="text-xs font-bold uppercase tracking-widest text-muted">
            Techniques this investigation used
          </h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {investigation.learning.techniques.map((technique) => (
              <span
                key={technique}
                className="rounded-full border border-line bg-surface-2 px-3.5 py-1.5 text-sm font-semibold text-foreground"
              >
                {technique}
              </span>
            ))}
          </div>
        </div>
      </div>
    </StepShell>
  );
}
