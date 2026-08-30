"use client";

import type { NarrativeStage } from "@/lib/types";

/**
 * Narrative mutation — the media's trail through time, stage by stage.
 * Each stage is a real dated node from the trail; the "changes" between
 * consecutive stages are derived from their observed captions. The trail is
 * shown as a sequence of events, not as a claim that anyone is being
 * deceptive.
 */
export default function NarrativeTrail({
  stages,
}: {
  stages: NarrativeStage[];
}) {
  if (stages.length < 2) return null;

  return (
    <div className="mt-6 rounded-3xl border border-line bg-surface p-6">
      <div className="flex items-center justify-between gap-3">
        <h3 className="font-semibold text-foreground">
          The story, in sequence
        </h3>
        <span className="rounded-full bg-accent/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-accent">
          {stages.length} stage{stages.length === 1 ? "" : "s"}
        </span>
      </div>
      <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">
        How the same media appeared over time, in the order the engine found
        it. The “changed” notes describe what is different from the stage
        before — never that anyone meant to mislead.
      </p>

      <ol className="mt-5 space-y-0">
        {stages.map((stage, i) => (
          <li key={stage.index} className="relative flex gap-4 pb-5 last:pb-0">
            {/* timeline rail */}
            <div className="flex flex-col items-center">
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[10px] font-bold ${
                  stage.claim
                    ? "border-warning/50 bg-warning/10 text-warning"
                    : "border-line bg-surface-2 text-muted"
                }`}
                aria-hidden="true"
              >
                {i + 1}
              </span>
              {i < stages.length - 1 ? (
                <span className="mt-1 w-px flex-1 bg-line" aria-hidden="true" />
              ) : null}
            </div>

            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                <p className="text-sm font-semibold text-foreground">
                  {stage.label}
                </p>
                {stage.date ? (
                  <span className="text-xs font-medium text-muted">
                    {stage.date}
                  </span>
                ) : null}
                {stage.claim ? (
                  <span className="rounded-full bg-warning/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest text-warning">
                    your post
                  </span>
                ) : null}
              </div>

              {stage.caption ? (
                <p className="mt-1 text-sm italic leading-relaxed text-muted">
                  “{stage.caption}”
                </p>
              ) : null}
              {stage.claim ? (
                <p className="mt-1 text-sm leading-relaxed text-foreground">
                  “{stage.claim}”
                </p>
              ) : null}

              {stage.source ? (
                <p className="mt-1 text-xs text-muted">
                  {stage.source}
                  {stage.media ? ` · ${stage.media}` : ""}
                </p>
              ) : null}

              {stage.changes.length > 0 ? (
                <ul className="mt-2 flex flex-wrap gap-1.5">
                  {stage.changes.map((change, j) => (
                    <li
                      key={j}
                      className="rounded-full border border-warning/30 bg-warning/[0.06] px-2.5 py-1 text-[11px] leading-none text-warning/90"
                    >
                      {change}
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
