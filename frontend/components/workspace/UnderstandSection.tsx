import type { Investigation } from "@/lib/types";
import ContextCard from "./ContextCard";

export default function UnderstandSection({
  investigation,
}: {
  investigation: Investigation;
}) {
  const checklist = investigation.checklist;

  return (
    <div className="space-y-6">
      <ContextCard investigation={investigation} />

      <section className="rounded-3xl border border-line bg-surface p-6">
        <h2 className="text-xs font-bold uppercase tracking-widest text-muted">
          What we verified
        </h2>
        {checklist.verified.length > 0 ? (
          <ul className="mt-4 space-y-3">
            {checklist.verified.map((item, i) => (
              <li key={i} className="rounded-xl border border-accent/30 bg-accent/10 p-4">
                <p className="flex items-start gap-2.5 font-medium leading-relaxed text-foreground">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent text-xs font-bold text-background">
                    ✓
                  </span>
                  {item.text}
                </p>
                {item.evidence.length > 0 ? (
                  <p className="mt-2 pl-8 text-xs leading-relaxed text-accent">
                    Evidence: {item.evidence.join(" · ")}
                  </p>
                ) : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-sm leading-relaxed text-muted">
            We could not verify anything about this media beyond the trail
            shown earlier.
          </p>
        )}

        <h2 className="mt-6 text-xs font-bold uppercase tracking-widest text-warning">
          What we couldn&apos;t verify
        </h2>
        {checklist.notVerified.length > 0 ? (
          <ul className="mt-3 space-y-2">
            {checklist.notVerified.map((item, i) => (
              <li
                key={i}
                className="rounded-xl border border-warning/30 bg-warning/10 p-4 text-sm leading-relaxed text-foreground"
              >
                <p className="flex items-start gap-2.5">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-warning text-xs font-bold text-background">
                    ✗
                  </span>
                  {item.text}
                </p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-sm leading-relaxed text-muted">
            Nothing left open — every item above is backed by evidence you can
            open yourself in the Evidence section.
          </p>
        )}
      </section>

      <section className="rounded-3xl border border-line bg-surface-2 p-6">
        <h2 className="text-xs font-bold uppercase tracking-widest text-warning">
          What this means
        </h2>
        <p className="mt-3 font-semibold leading-relaxed">
          {investigation.guidance.boundary.no_verdict}
        </p>
        <p className="mt-2 text-sm leading-relaxed text-muted">
          {investigation.guidance.boundary.no_intent}
        </p>
        <p className="mt-2 text-sm leading-relaxed text-muted">
          {investigation.guidance.boundary.significance_is_yours}
        </p>
      </section>

      <section className="rounded-3xl border border-warning/30 bg-warning/10 p-6">
        <h2 className="text-xs font-bold uppercase tracking-widest text-warning">
          Your next question
        </h2>
        <p className="mt-3 text-xl font-semibold leading-snug text-foreground">
          {investigation.guidance.guidedQuestion}
        </p>
      </section>
    </div>
  );
}
