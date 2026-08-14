import type { Investigation } from "@/lib/types";
import {
  ChangeTag,
  ColumnHeader,
  comparisonRows,
  isChanged,
} from "./contextBits";

export default function ContextComparison({
  investigation,
}: {
  investigation: Investigation;
}) {
  const insufficient = investigation.contextStatus === "INSUFFICIENT";
  const changed = !insufficient && investigation.changes.length > 0;
  const rows = insufficient ? [] : comparisonRows(investigation);
  const guidedQuestion = investigation.guidance?.guidedQuestion;

  if (insufficient) {
    return (
      <div className="rounded-3xl border border-warning/30 bg-warning/10 p-6">
        <p className="text-2xl font-bold tracking-tight text-warning">
          Context couldn&apos;t be compared
        </p>
        <p className="mt-3 text-sm leading-relaxed text-warning/90">
          The sources we discovered discuss this claim, but none could be
          verified as the same media, so no earlier version of this media
          could be established. Without a verified origin, context cannot be
          compared — this is not the same as finding that the context is
          unchanged.
        </p>
        <p className="mt-3 rounded-xl bg-background/40 px-4 py-3 text-sm italic leading-relaxed text-muted">
          “{investigation.summary}”
        </p>
      </div>
    );
  }

  return (
    <>
      <div
        className={`rounded-3xl border p-6 ${
          changed
            ? "border-accent/40 bg-accent/10"
            : "border-line bg-surface"
        }`}
      >
        <p
          className={`text-3xl font-bold leading-tight tracking-tight ${
            changed ? "text-accent" : "text-foreground"
          }`}
        >
          {changed ? "Same media. Different story." : "The story didn't change"}
        </p>
        <p className="mt-3 max-w-xl text-sm leading-relaxed text-muted">
          {changed
            ? `We compared the earliest verified version with the post you submitted and found differences across ${investigation.changes.length} dimension${
                investigation.changes.length === 1 ? "" : "s"
              }.`
            : "The earliest version we found and the version you submitted agree on every dimension we compare. Nothing was re-contextualized."}
        </p>
        <p className="mt-3 rounded-xl bg-background/40 px-4 py-3 text-sm italic leading-relaxed text-muted">
          “{investigation.summary}”
        </p>
      </div>

      <div className="mt-6 overflow-hidden rounded-3xl border border-line bg-surface">
        <div className="grid grid-cols-1 gap-3 border-b border-line bg-surface-2 p-5 sm:grid-cols-[1fr_auto_1fr] sm:items-center">
          <ColumnHeader
            label="Earliest found"
            date={investigation.originalSource.date}
            source={investigation.originalSource.source}
            align="left"
          />
          <span className="hidden text-xs font-bold uppercase tracking-widest text-muted sm:block">
            vs
          </span>
          <ColumnHeader
            label="Your post"
            date={investigation.currentContext.date}
            source={investigation.currentContext.source}
            align="right"
          />
        </div>

        {rows.map((row) => (
          <div
            key={row.dimension}
            className="grid grid-cols-1 gap-3 border-t border-line p-5 sm:grid-cols-[1fr_auto_1fr] sm:items-center"
          >
            <p className="text-sm leading-relaxed text-muted sm:text-left">
              {row.original}
            </p>
            <div className="sm:justify-self-center">
              <ChangeTag type={row.type} dimension={row.dimension} />
            </div>
            <p
              className={`text-sm font-medium leading-relaxed ${
                isChanged(row.type) ? "text-foreground" : "text-muted"
              } sm:text-right`}
            >
              {row.current}
            </p>
          </div>
        ))}
      </div>

      <div className="mt-6 rounded-3xl border border-line bg-surface p-6">
        <p className="text-lg font-semibold leading-snug text-foreground">
          SourceTrail doesn&apos;t decide what this means.{" "}
          <span className="text-accent">You do.</span>
        </p>
        {guidedQuestion ? (
          <p className="mt-3 text-sm leading-relaxed text-muted">
            Before deciding anything, ask: <strong>{guidedQuestion}</strong>
          </p>
        ) : null}
      </div>
    </>
  );
}
