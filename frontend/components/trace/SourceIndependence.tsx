import type { ReactNode } from "react";

import type { Investigation } from "@/lib/types";

function LevelCard({
  eyebrow,
  title,
  children,
}: {
  eyebrow: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <div className="rounded-2xl border border-line bg-surface p-4">
      <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
        {eyebrow}
      </p>
      <p className="mt-0.5 text-sm font-semibold text-foreground">{title}</p>
      <ul className="mt-3 space-y-2">{children}</ul>
    </div>
  );
}

export default function SourceIndependence({
  sourceIndependence,
}: {
  sourceIndependence: Investigation["sourceIndependence"];
}) {
  const { sources, publishers, groups } = sourceIndependence;

  return (
    <div className="space-y-4">
      {/* Level 1 — every source found */}
      <LevelCard
        eyebrow="Level 1 · Sources found"
        title={`${sources.length} source(s) on the trail`}
      >
        {sources.map((source) => (
          <li
            key={`${source.name}-${source.domain ?? ""}`}
            className="flex items-center justify-between gap-2 text-sm"
          >
            <span className="font-medium text-foreground">{source.name}</span>
            <span className="text-xs text-muted">
              {source.role ?? "source"}
            </span>
          </li>
        ))}
      </LevelCard>

      {/* Level 2 — grouped by publisher */}
      <LevelCard
        eyebrow="Level 2 · Publishers"
        title={`${publishers.length} distinct publisher(s)`}
      >
        {publishers.map((publisher) => (
          <li
            key={publisher.publisher}
            className="flex items-center justify-between gap-2 text-sm"
          >
            <span className="flex items-center gap-2 font-medium text-foreground">
              {publisher.publisher}
              {publisher.independent ? (
                <span className="rounded-full bg-accent/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest text-accent">
                  corroborates
                </span>
              ) : (
                <span className="rounded-full bg-line px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest text-muted">
                  not independent
                </span>
              )}
            </span>
            <span className="text-xs text-muted">
              {publisher.sourceCount}{" "}
              {publisher.sourceCount === 1 ? "source" : "sources"}
            </span>
          </li>
        ))}
      </LevelCard>

      {/* Level 3 — independent evidence groups */}
      <LevelCard
        eyebrow="Level 3 · Independent evidence"
        title={`${groups.length} independent evidence group(s)`}
      >
        {groups.length === 0 ? (
          <li className="text-sm text-muted">
            No publisher independently corroborates the findings.
          </li>
        ) : (
          groups.map((group) => (
            <li key={group.publisher} className="text-sm">
              <span className="font-medium text-foreground">
                {group.publisher}
              </span>
              <span className="ml-2 text-xs text-muted">
                {group.evidenceTypes.join(", ")}
              </span>
              {group.note ? (
                <p className="mt-1 text-xs leading-relaxed text-muted">
                  {group.note}
                </p>
              ) : null}
            </li>
          ))
        )}
      </LevelCard>

      <p className="rounded-xl bg-surface px-3 py-2 text-xs leading-relaxed text-muted">
        Multiple websites repeating the same source are not multiple
        confirmations — sources ≠ publishers ≠ independent evidence groups.
      </p>
    </div>
  );
}
