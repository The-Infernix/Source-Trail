"use client";

import StepShell from "@/components/StepShell";
import Cta from "@/components/ui/Cta";
import { useInvestigation } from "@/lib/useInvestigation";

const changeStyle: Record<string, string> = {
  changed: "bg-amber-50 ring-amber-200",
  missing: "bg-red-50 ring-red-200",
  same: "bg-stone-50 ring-stone-100",
};

export default function ContextPage() {
  const investigation = useInvestigation();
  const noVerdict = investigation.assessment === "NO_VERDICT";

  return (
    <StepShell
      step="context"
      eyebrow="Step 5 · CONTEXT"
      title="What changed?"
      subtitle="SourceTrail compared the earliest version it found with the version you saw, across the dimensions that shape meaning."
      footer={
        <>
          <Cta href="/investigate/trace" variant="ghost">
            ← Back
          </Cta>
          <Cta href="/investigate/verify">
            Examine the evidence
            <span aria-hidden="true">→</span>
          </Cta>
        </>
      }
    >
      {investigation.changes.length > 0 ? (
        <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-sm">
          <div className="grid grid-cols-[1fr_1.2fr_1.2fr] gap-0 border-b border-stone-200 bg-stone-50 text-xs font-bold uppercase tracking-widest text-stone-500">
            <div className="px-4 py-3">Dimension</div>
            <div className="px-4 py-3">Original</div>
            <div className="px-4 py-3">Current post</div>
          </div>
          {investigation.changes.map((change, i) => (
            <div
              key={change.dimension}
              className={`grid grid-cols-[1fr_1.2fr_1.2fr] gap-0 text-sm ${
                i > 0 ? "border-t border-stone-100" : ""
              }`}
            >
              <div className="px-4 py-3 font-semibold text-stone-900">
                {change.dimension}
              </div>
              <div className="px-4 py-3 text-stone-600">{change.original}</div>
              <div className="px-4 py-3">
                <span
                  className={`inline-block rounded-lg px-2 py-1 ring-1 ${changeStyle[change.type]}`}
                >
                  {change.current}
                </span>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
          <p className="font-semibold text-stone-900">
            No contextual differences detected
          </p>
          <p className="mt-2 text-sm leading-relaxed text-stone-600">
            The earliest version we found and the version you submitted agree on
            every dimension we compare. Nothing was re-contextualized.
          </p>
        </div>
      )}

      {noVerdict ? (
        <div className="mt-6 rounded-2xl border border-orange-200 bg-orange-50 p-5">
          <p className="flex items-center gap-2 font-semibold text-orange-900">
            <span className="text-xl" aria-hidden="true">
              🔎
            </span>
            Context investigation complete
          </p>
          <p className="mt-2 text-sm leading-relaxed text-orange-900/90">
            We compared the earliest version of this media with the version you
            submitted and recorded every difference we could evidence. A verdict
            is not part of this version of SourceTrail — the differences are
            yours to judge.
          </p>
          <p className="mt-3 rounded-xl bg-white/70 p-3 text-sm font-medium text-stone-800">
            “{investigation.summary}”
          </p>
        </div>
      ) : (
        <div className="mt-6 rounded-2xl border border-orange-200 bg-orange-50 p-5">
          <p className="flex items-center gap-2 font-semibold text-orange-900">
            <span className="text-xl" aria-hidden="true">
              ⚠️
            </span>
            Context mismatch detected
          </p>
          <p className="mt-2 text-sm leading-relaxed text-orange-900/90">
            The image appears authentic, but the current post associates it with
            a different event, date and location. The media isn’t fake — the
            context is wrong.
          </p>
          <p className="mt-3 rounded-xl bg-white/70 p-3 text-sm font-medium text-stone-800">
            “{investigation.summary}”
          </p>
        </div>
      )}
    </StepShell>
  );
}
