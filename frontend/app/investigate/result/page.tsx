"use client";

import StepShell from "@/components/StepShell";
import Cta from "@/components/ui/Cta";
import { useInvestigation } from "@/lib/useInvestigation";

export default function ResultPage() {
  const investigation = useInvestigation();
  const noVerdict = investigation.assessment === "NO_VERDICT";

  const trailLine = investigation.trail
    .map((n) => n.label)
    .join(" → ");

  const evidenceCount =
    investigation.evidence.primary.length +
    investigation.evidence.supporting.length +
    investigation.evidence.conflicting.length;

  const evidenceLine = noVerdict
    ? `${investigation.changes.length} contextual difference(s) detected, backed by ${evidenceCount} evidence item(s).`
    : "Evidence supports the original event — but not the current context.";

  return (
    <StepShell
      step="result"
      eyebrow="Step 7 · Result"
      title="The Context Card"
      subtitle="Everything the investigation found, condensed into something you can understand in about five seconds."
      footer={
        <>
          <Cta href="/investigate/verify" variant="ghost">
            ← Back
          </Cta>
          <Cta href="/investigate/learn">
            What can you learn?
            <span aria-hidden="true">→</span>
          </Cta>
        </>
      }
    >
      <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-sm">
        <div className="bg-gradient-to-br from-orange-600 to-red-600 px-6 py-6 text-white">
          <p className="text-xs font-bold uppercase tracking-widest text-orange-100">
            Assessment
          </p>
          <p className="mt-1 text-2xl font-bold">
            {noVerdict
              ? "Context investigation complete"
              : `⚠️ ${investigation.assessmentLabel}`}
          </p>
          <p className="mt-2 text-sm leading-relaxed text-orange-50">
            {noVerdict
              ? "A→F investigation finished. No verdict yet — the evidence is yours to judge."
              : investigation.summary}
          </p>
        </div>

        <div className="p-6">
          <h2 className="text-xs font-bold uppercase tracking-widest text-stone-400">
            What we found
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-stone-700">
            We compared the earliest version we could find of this media with
            the version you submitted and detected{" "}
            <span className="font-semibold text-stone-900">
              {investigation.changes.length} contextual difference(s)
            </span>
            . The earliest version dates to{" "}
            <span className="font-semibold text-stone-900">
              {investigation.originalSource.date || "an unknown date"}
            </span>{" "}
            {investigation.originalSource.location
              ? `at ${investigation.originalSource.location}`
              : ""}
            .
          </p>

          {investigation.trail.length > 0 ? (
            <div className="mt-5 rounded-xl border border-stone-200 bg-stone-50 p-4">
              <h3 className="text-xs font-bold uppercase tracking-widest text-stone-400">
                The trail in one line
              </h3>
              <p className="mt-1.5 text-sm font-medium text-stone-800">
                {trailLine}
              </p>
            </div>
          ) : null}

          <h2 className="mt-6 text-xs font-bold uppercase tracking-widest text-stone-400">
            Evidence summary
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-stone-700">
            {evidenceLine}
          </p>

          <div className="mt-6 rounded-xl border border-orange-200 bg-orange-50 p-4">
            <h3 className="text-xs font-bold uppercase tracking-widest text-orange-700">
              Why it matters
            </h3>
            <p className="mt-1.5 text-sm font-semibold leading-relaxed text-stone-900">
              {investigation.learning.takeaway}
            </p>
          </div>
        </div>
      </div>
    </StepShell>
  );
}
