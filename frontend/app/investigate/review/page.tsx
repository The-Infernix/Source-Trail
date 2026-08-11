"use client";

import Cta from "@/components/ui/Cta";
import StepShell from "@/components/StepShell";
import { getStoredInput } from "@/lib/api";
import { useInvestigation } from "@/lib/useInvestigation";

const typeLabels: Record<string, { icon: string; label: string }> = {
  text: { icon: "📝", label: "Pasted text" },
  url: { icon: "🔗", label: "Link" },
  image: { icon: "🖼️", label: "Image / screenshot" },
  screenshot: { icon: "🖼️", label: "Screenshot" },
};

export default function ReviewPage() {
  const investigation = useInvestigation();
  const input = getStoredInput();
  const typeLabel =
    (input && typeLabels[input.type]) ?? { icon: "📝", label: "Text post" };
  const sourceLabel = input
    ? input.type === "url"
      ? "The link you submitted"
      : input.type === "text"
        ? "Pasted message"
        : "The image URL you submitted"
    : "Submitted content";

  return (
    <StepShell
      step="review"
      eyebrow="Step 2 · Claim Review"
      title="Is this the claim you want to investigate?"
      subtitle="SourceTrail extracted the core claim from your content. Confirm it, then continue to the trail."
    >
      <div className="rounded-2xl border border-stone-200 bg-white shadow-sm">
        <div className="border-b border-stone-100 p-5">
          <p className="text-xs font-semibold uppercase tracking-widest text-stone-400">
            Detected claim
          </p>
          <p className="mt-2 text-lg font-medium leading-relaxed text-stone-900">
            “{investigation.claim}”
          </p>
        </div>
        <div className="grid gap-4 p-5 sm:grid-cols-3">
          <div className="rounded-xl bg-stone-50 p-4">
            <p className="text-xs font-semibold uppercase tracking-widest text-stone-400">
              Entities
            </p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {investigation.entities.map((e) => (
                <span
                  key={e}
                  className="rounded-full bg-white px-2.5 py-1 text-xs font-semibold text-stone-700 ring-1 ring-stone-200"
                >
                  {e}
                </span>
              ))}
            </div>
          </div>
          <div className="rounded-xl bg-stone-50 p-4">
            <p className="text-xs font-semibold uppercase tracking-widest text-stone-400">
              Content type
            </p>
            <p className="mt-2 text-sm font-medium text-stone-800">
              {typeLabel.icon} {typeLabel.label}
            </p>
          </div>
          <div className="rounded-xl bg-stone-50 p-4">
            <p className="text-xs font-semibold uppercase tracking-widest text-stone-400">
              Source
            </p>
            <p className="mt-2 text-sm font-medium text-stone-800">
              {sourceLabel}
            </p>
          </div>
        </div>
      </div>

      <div className="mt-4 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
        <span className="font-semibold">Why confirm?</span> The AI should never
        silently decide what you meant. You stay in control of the
        investigation.
      </div>

      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Cta href="/investigate/progress">
          Yes, investigate
          <span aria-hidden="true">→</span>
        </Cta>
        <Cta href="/investigate" variant="secondary">
          Edit input
        </Cta>
      </div>
    </StepShell>
  );
}
