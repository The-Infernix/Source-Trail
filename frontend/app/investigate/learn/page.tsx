"use client";

import StepShell from "@/components/StepShell";
import Cta from "@/components/ui/Cta";
import { useInvestigation } from "@/lib/useInvestigation";

export default function LearnPage() {
  const learning = useInvestigation().learning;
  return (
    <StepShell
      step="learn"
      eyebrow="Step 8 · LEARN"
      title="What did you learn?"
      subtitle="SourceTrail doesn't want you to depend on it. Every investigation teaches you the verification technique, so you can do it yourself next time."
      footer={
        <>
          <Cta href="/investigate/result" variant="ghost">
            ← Back
          </Cta>
          <Cta href="/investigate">Try another investigation</Cta>
        </>
      }
    >
      <div className="space-y-5">
        <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm">
          <h2 className="text-xs font-bold uppercase tracking-widest text-stone-400">
            🧠 What happened?
          </h2>
          <p className="mt-2 text-base font-medium leading-relaxed text-stone-900">
            {learning.whatHappened}
          </p>
        </div>

        <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm">
          <h2 className="text-xs font-bold uppercase tracking-widest text-stone-400">
            🎭 Why is it misleading?
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-stone-700">
            {learning.whyMisleading}
          </p>
        </div>

        <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm">
          <h2 className="text-xs font-bold uppercase tracking-widest text-stone-400">
            🔎 Verification techniques used
          </h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {learning.techniques.map((t) => (
              <span
                key={t}
                className="rounded-full bg-stone-100 px-3.5 py-1.5 text-sm font-semibold text-stone-800"
              >
                {t}
              </span>
            ))}
          </div>
        </div>

        <div className="rounded-2xl bg-stone-900 p-6 text-white">
          <h2 className="text-xs font-bold uppercase tracking-widest text-orange-400">
            Remember this next time
          </h2>
          <p className="mt-2 text-xl font-semibold leading-snug">
            {learning.takeaway}
          </p>
        </div>

        <div className="rounded-2xl border border-orange-200 bg-orange-50 p-5">
          <h2 className="text-xs font-bold uppercase tracking-widest text-orange-700">
            Your next step
          </h2>
          <p className="mt-2 text-base font-medium leading-relaxed text-stone-900">
            {learning.nextTime}
          </p>
        </div>
      </div>
    </StepShell>
  );
}
