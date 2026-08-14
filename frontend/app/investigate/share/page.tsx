"use client";

import { useState } from "react";

import StepShell from "@/components/StepShell";
import EmptyInvestigation from "@/components/investigate/EmptyInvestigation";
import Cta from "@/components/ui/Cta";
import { useInvestigation } from "@/lib/useInvestigation";

export default function SharePage() {
  const investigation = useInvestigation();
  const [copied, setCopied] = useState(false);
  if (!investigation) return <EmptyInvestigation />;

  const differenceCount = investigation.changes.length;
  const changeExample = investigation.changes
    .slice(0, 3)
    .map((c) => c.dimension.toLowerCase())
    .join(", ");

  const shareText = [
    "I checked this before sharing it.",
    `SourceTrail found ${differenceCount} contextual difference(s) (e.g. ${changeExample}).`,
    `What I verified: ${investigation.checklist.verified
      .map((item) => item.text)
      .join(" ")}`,
    `What I couldn't verify: ${investigation.checklist.notVerified
      .map((item) => item.text)
      .join(" ")}`,
    `My part: ${investigation.yourPart.headline}`,
    `Trail: ${investigation.trail.map((n) => n.label).join(" → ")}`,
  ].join("\n");

  async function copy() {
    try {
      await navigator.clipboard.writeText(shareText);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }

  return (
    <StepShell
      step="share"
      eyebrow="Share"
      title="Share what you checked"
      subtitle="If you pass this on, here is a copy-ready way to do it without fear-mongering or noise."
      footer={
        <>
          <Cta href="/investigate/learn" variant="ghost">
            ← Back
          </Cta>
          <Cta href="/investigate">Start another investigation</Cta>
        </>
      }
    >
      <div className="space-y-5">
        {/* COPY-READY BLOCK */}
        <section className="rounded-2xl border border-line bg-surface p-6">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-xs font-bold uppercase tracking-widest text-muted">
              Copy this
            </h2>
            <button
              type="button"
              onClick={copy}
              className="inline-flex h-9 items-center justify-center gap-2 rounded-full bg-accent px-4 text-xs font-semibold text-background transition-colors hover:bg-accent/90"
            >
              {copied ? "Copied ✓" : "Copy to clipboard"}
            </button>
          </div>
          <pre className="mt-4 overflow-x-auto whitespace-pre-wrap rounded-xl border border-line bg-background/60 p-4 font-sans text-sm leading-relaxed text-foreground">
            {shareText}
          </pre>
        </section>

        {/* GENTLENESS LINE */}
        <section className="rounded-2xl border border-accent/30 bg-accent/10 p-6">
          <h2 className="text-xs font-bold uppercase tracking-widest text-accent">
            A gentle way to share
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-foreground">
            Warn without being annoying: no scolding, no &quot;you&apos;re
            spreading fake news&quot; — just what you checked and what you
            found. You don&apos;t need to convince anyone; you just made it easy
            for them to look.
          </p>
        </section>
      </div>
    </StepShell>
  );
}
