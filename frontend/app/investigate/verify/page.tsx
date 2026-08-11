"use client";

import StepShell from "@/components/StepShell";
import Cta from "@/components/ui/Cta";
import { useInvestigation } from "@/lib/useInvestigation";

const groups = [
  {
    key: "primary" as const,
    dot: "bg-emerald-500",
    badge: "Primary evidence",
    title: "Original source",
  },
  {
    key: "supporting" as const,
    dot: "bg-sky-500",
    badge: "Independent reporting",
    title: "Supporting evidence",
  },
  {
    key: "conflicting" as const,
    dot: "bg-amber-500",
    badge: "Conflicting evidence",
    title: "Challenges the current claim",
  },
];

export default function VerifyPage() {
  const investigation = useInvestigation();
  return (
    <StepShell
      step="verify"
      eyebrow="Step 6 · VERIFY"
      title="What evidence do we have?"
      subtitle="Organized evidence instead of a messy search-results dump. You decide what it means."
      footer={
        <>
          <Cta href="/investigate/context" variant="ghost">
            ← Back
          </Cta>
          <Cta href="/investigate/result">
            View the result
            <span aria-hidden="true">→</span>
          </Cta>
        </>
      }
    >
      <div className="space-y-5">
        {groups.map((group) => (
          <div
            key={group.key}
            className="rounded-2xl border border-stone-200 bg-white shadow-sm"
          >
            <div className="flex items-center gap-2.5 border-b border-stone-100 px-5 py-3.5">
              <span className={`h-2.5 w-2.5 rounded-full ${group.dot}`} />
              <p className="text-xs font-bold uppercase tracking-widest text-stone-500">
                {group.badge}
              </p>
            </div>
            <ul className="divide-y divide-stone-100">
              {investigation.evidence[group.key].map((item) => (
                <li key={item.title} className="px-5 py-4">
                  <p className="font-semibold text-stone-900">{item.title}</p>
                  <p className="mt-1 text-sm leading-relaxed text-stone-600">
                    {item.description}
                  </p>
                  {item.source ? (
                    <p className="mt-2 text-xs font-medium text-stone-400">
                      Source: {item.source}
                    </p>
                  ) : null}
                </li>
              ))}
              {investigation.evidence[group.key].length === 0 ? (
                <li className="px-5 py-4 text-sm text-stone-500">
                  No {group.title.toLowerCase()} found.
                </li>
              ) : null}
            </ul>
          </div>
        ))}
      </div>

      <div className="mt-6 rounded-2xl border border-stone-200 bg-stone-900 p-5 text-white">
        <p className="font-semibold">Evidence strength</p>
        <p className="mt-2 text-sm leading-relaxed text-stone-300">
          {investigation.evidence.primary.length} primary,{" "}
          {investigation.evidence.supporting.length} supporting and{" "}
          {investigation.evidence.conflicting.length} conflicting item(s) were
          attached to the changes detected in Context. There is no percentage
          score here, because a claim this nuanced can’t be reduced to a number.
        </p>
      </div>
    </StepShell>
  );
}
