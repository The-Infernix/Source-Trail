import type { Investigation } from "@/lib/types";

export default function YourPartSection({
  investigation,
}: {
  investigation: Investigation;
}) {
  const yourPart = investigation.yourPart;

  return (
    <div className="space-y-5">
      <section className="breathe-glow rounded-3xl bg-accent p-8 text-background">
        <p className="text-xs font-bold uppercase tracking-widest text-background/70">
          Your part — one thing you can do
        </p>
        <h2 className="mt-3 text-2xl font-bold leading-snug">
          {yourPart.headline}
        </h2>
        <p className="mt-3 text-sm leading-relaxed text-background/80">
          {yourPart.why}
        </p>
      </section>

      <section className="rounded-3xl border border-line bg-surface p-6">
        <h2 className="text-xs font-bold uppercase tracking-widest text-muted">
          Why this action
        </h2>
        <p className="mt-3 text-sm leading-relaxed text-muted">
          {yourPart.why}
        </p>
        <div className="mt-4 rounded-lg border border-line bg-surface-2 px-3 py-2">
          <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
            Grounded in
          </p>
          <p className="mt-0.5 font-mono text-xs text-foreground">
            {yourPart.basis}
          </p>
        </div>
      </section>

      <section className="rounded-3xl border border-warning/30 bg-warning/10 p-6">
        <h2 className="text-xs font-bold uppercase tracking-widest text-warning">
          Where this leads
        </h2>
        <p className="mt-3 text-sm leading-relaxed text-foreground">
          {yourPart.linksTo} is where the evidence for this lives. Open it,
          compare it yourself, and decide what the differences mean for you.
        </p>
      </section>
    </div>
  );
}
