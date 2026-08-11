"use client";

import StepShell from "@/components/StepShell";
import SourceIndependence from "@/components/trace/SourceIndependence";
import SourceTimeline from "@/components/trace/SourceTimeline";
import Cta from "@/components/ui/Cta";
import { useInvestigation } from "@/lib/useInvestigation";

export default function TracePage() {
  const investigation = useInvestigation();
  return (
    <StepShell
      step="trace"
      eyebrow="Step 4 · TRACE"
      title="Where did this come from?"
      subtitle="SourceTrail searched the web and walked the information backwards — from the viral post to the earliest appearance it could find."
      footer={
        <>
          <Cta href="/investigate/progress" variant="ghost">
            ← Back
          </Cta>
          <Cta href="/investigate/context">
            See what changed
            <span aria-hidden="true">→</span>
          </Cta>
        </>
      }
    >
      <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
        <SourceTimeline trail={investigation.trail} />
      </div>

      <div className="mt-6 rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between gap-3">
          <h2 className="font-semibold text-stone-900">
            Source relationships
          </h2>
          <span className="rounded-full bg-stone-100 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-stone-500">
            popularity ≠ credibility
          </span>
        </div>
        <p className="mt-2 text-sm leading-relaxed text-stone-600">
          {investigation.sourceIndependence.conclusion}
        </p>
        <div className="mt-6">
          <SourceIndependence
            sourceIndependence={investigation.sourceIndependence}
          />
        </div>
      </div>
    </StepShell>
  );
}
