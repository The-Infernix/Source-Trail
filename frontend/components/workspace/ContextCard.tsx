import type { Investigation } from "@/lib/types";
import { getGuidanceShape } from "@/lib/guidance";
import Reveal from "@/components/motion/Reveal";
import {
  ChangeTag,
  comparisonRows,
  dimensionLabel,
  isChanged,
} from "./contextBits";

function SideColumn({
  label,
  location,
  date,
  source,
  tone,
}: {
  label: string;
  location: string;
  date: string;
  source: string;
  tone: "warning" | "accent" | "neutral";
}) {
  const text =
    tone === "warning" ? "text-warning" : tone === "accent" ? "text-accent" : "text-foreground";
  return (
    <div>
      <p className={`text-[10px] font-bold uppercase tracking-widest ${text}`}>
        {label}
      </p>
      <p className="mt-2 text-lg font-bold leading-tight text-foreground">
        {location || "—"}
      </p>
      <p className="mt-1 text-sm text-muted">{date || "—"}</p>
      {source ? <p className="mt-1 text-xs text-muted">{source}</p> : null}
    </div>
  );
}

/**
 * The Context Card — the single strongest statement SourceTrail can make.
 *
 * It never issues a truth verdict. It shows the original vs the claim you
 * saw, marks what changed, and hands the meaning back to the user.
 */
export default function ContextCard({
  investigation,
}: {
  investigation: Investigation;
}) {
  const shape = getGuidanceShape(investigation);

  if (shape === "insufficient") {
    return (
      <Reveal>
        <section className="overflow-hidden rounded-3xl border border-warning/30 bg-warning/5">
        <div className="border-b border-warning/20 p-6 sm:p-8">
          <span className="inline-flex items-center gap-2 rounded-full border border-warning/40 bg-warning/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-warning">
            ◌ Could not compare
          </span>
          <h3 className="mt-4 text-2xl font-bold leading-tight tracking-tight text-foreground sm:text-3xl">
            No reliable origin was established.
          </h3>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-muted">
            None of the sources we found could be verified as the same media,
            so there was nothing to compare this version against. The trail
            above is discovery-only — related coverage, not a confirmed origin.
          </p>
        </div>
        <div className="p-6 sm:p-8">
          <p className="rounded-2xl bg-warning/10 px-4 py-3 text-sm leading-relaxed text-warning">
            This is not the same as finding that the context is unchanged.
          </p>
        </div>
        </section>
      </Reveal>
    );
  }

  const changed = shape === "changed";
  const tone = changed ? "warning" : "accent";
  const rows = comparisonRows(investigation);

  return (
    <Reveal>
      <section
        className={`overflow-hidden rounded-3xl border ${
          changed ? "border-warning/30 bg-warning/5" : "border-accent/30 bg-accent/5"
        }`}
      >
      <div
        className={`border-b p-6 sm:p-8 ${
          changed ? "border-warning/20" : "border-accent/20"
        }`}
      >
        <span
          className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-[10px] font-bold uppercase tracking-widest ${
            changed
              ? "border-warning/40 bg-warning/10 text-warning"
              : "border-accent/40 bg-accent/10 text-accent"
          }`}
        >
          {changed ? "⚠ Context changed" : "✓ Context consistent"}
        </span>
        <h3 className="mt-4 text-2xl font-bold leading-tight tracking-tight text-foreground sm:text-3xl">
          {changed
            ? "This media appears to predate the claim."
            : "This media matches its earliest version."}
        </h3>
        <p className="mt-3 max-w-xl text-sm leading-relaxed text-muted">
          {changed
            ? "The earliest version we could verify and the version you saw are the same media with a different story attached."
            : "The earliest version we could verify and the version you saw agree on every dimension we compare. Nothing was re-contextualized."}
        </p>
      </div>

      <div
        className={`grid grid-cols-1 gap-5 border-b p-6 sm:grid-cols-2 sm:p-8 ${
          changed ? "border-warning/20" : "border-accent/20"
        }`}
      >
        <SideColumn
          label="Original"
          location={investigation.originalSource.location}
          date={investigation.originalSource.date}
          source={investigation.originalSource.source}
          tone="neutral"
        />
        <SideColumn
          label="Claim you saw"
          location={investigation.currentContext.location}
          date={investigation.currentContext.date}
          source={investigation.currentContext.source}
          tone={tone}
        />
      </div>

      <ul className={`divide-y p-2 sm:p-4 ${changed ? "divide-warning/10" : "divide-accent/10"}`}>
        {rows.map((row) => (
          <li
            key={row.dimension}
            className={`flex flex-wrap items-center justify-between gap-x-4 gap-y-1.5 rounded-2xl px-3 py-3 ${
              isChanged(row.type) ? "bg-warning/5" : ""
            }`}
          >
            <div className="flex min-w-0 flex-1 items-center gap-3">
              <span className="w-24 shrink-0 text-[10px] font-bold uppercase tracking-widest text-muted">
                {dimensionLabel(row.dimension)}
              </span>
              <span className="truncate text-sm text-muted">{row.original}</span>
              {isChanged(row.type) ? (
                <span className="text-muted" aria-hidden="true">
                  →
                </span>
              ) : null}
              <span
                className={`truncate text-sm font-medium ${
                  isChanged(row.type) ? "text-foreground" : "text-muted"
                }`}
              >
                {row.current}
              </span>
            </div>
            <ChangeTag type={row.type} dimension={row.dimension} tone="card" />
          </li>
        ))}
      </ul>

      <div
        className={`p-6 sm:p-8 ${
          changed ? "border-t border-warning/20 bg-warning/10" : "border-t border-accent/20 bg-accent/10"
        }`}
      >
        <p
          className={`text-sm leading-relaxed ${
            changed ? "text-warning" : "text-accent"
          }`}
        >
          {changed
            ? "SourceTrail does not decide what this means. You decide whether the difference matters."
            : "Consistent context is not a truth verdict — the claim itself still deserves your own check."}
        </p>
        </div>
      </section>
    </Reveal>
  );
}
