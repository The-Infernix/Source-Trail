"use client";

import { motion } from "motion/react";
import type { Investigation } from "@/lib/types";

export interface FeedPhase {
  id: string;
  /** What the step is doing while the engine is still running. */
  label: string;
  /** What it actually found, once the real investigation lands. */
  doneLabel: (inv: Investigation) => string;
  /** The genuinely network-bound stage (reverse-image search). */
  slow?: boolean;
}

export function evidenceCount(inv: Investigation): number {
  return (
    inv.evidence.primary.length +
    inv.evidence.supporting.length +
    inv.evidence.conflicting.length
  );
}

export const FEED_PHASES: FeedPhase[] = [
  {
    id: "a",
    label: "Reading your submission",
    doneLabel: () => "Read your submission",
  },
  {
    id: "b",
    label: "Extracting the claim",
    doneLabel: (inv) => {
      const parts = inv.claimComponents?.length ?? 0;
      const entityBits = `${inv.entities.length} entit${
        inv.entities.length === 1 ? "y" : "ies"
      }`;
      return parts > 0
        ? `Claim extracted · ${entityBits} · ${parts} parts`
        : `Claim extracted · ${entityBits}`;
    },
  },
  {
    id: "c",
    label: "Searching for earlier versions",
    slow: true,
    doneLabel: (inv) => {
      const count = inv.search?.sourceCount ?? inv.sourceIndependence.sources.length;
      const imageBits =
        (inv.search?.imageMatchCount ?? 0) > 0
          ? ` · ${inv.search?.imageMatchCount} image match${
              (inv.search?.imageMatchCount ?? 0) === 1 ? "" : "es"
            }`
          : "";
      return `${count} source${count === 1 ? "" : "s"} discovered${imageBits}`;
    },
  },
  {
    id: "d",
    label: "Building the provenance trail",
    doneLabel: (inv) => {
      const graphNodes = inv.graph?.nodes?.length ?? 0;
      if (graphNodes > 0)
        return `${graphNodes} node${graphNodes === 1 ? "" : "s"} on the graph`;
      return `${inv.trail.length} step${inv.trail.length === 1 ? "" : "s"} on the trail`;
    },
  },
  {
    id: "e",
    label: "Comparing the two contexts",
    doneLabel: (inv) => {
      if (inv.contextStatus === "INSUFFICIENT")
        return "No reliable origin — context not compared";
      return inv.changes.length > 0
        ? `${inv.changes.length} contextual difference${
            inv.changes.length === 1 ? "" : "s"
          } found`
        : "Context matches the earliest version";
    },
  },
  {
    id: "f",
    label: "Checking independent evidence",
    doneLabel: (inv) =>
      `${evidenceCount(inv)} evidence item${
        evidenceCount(inv) === 1 ? "" : "s"
      } organized`,
  },
  {
    id: "g",
    label: "Preparing your part",
    doneLabel: (inv) => `One action ready — “${inv.yourPart.headline}”`,
  },
];

export function feedSummary(inv: Investigation): {
  tone: "warning" | "accent" | "neutral";
  text: string;
} {
  if (inv.contextStatus === "INSUFFICIENT") {
    return {
      tone: "warning",
      text: "No reliable origin verified — the trail is discovery only",
    };
  }
  if (inv.changes.length > 0) {
    return {
      tone: "accent",
      text: `${inv.changes.length} contextual difference${
        inv.changes.length === 1 ? "" : "s"
      } found — same media, different story`,
    };
  }
  return {
    tone: "accent",
    text: "No contextual differences found — the story didn't change",
  };
}

interface ActivityFeedProps {
  feedDone: number;
  feedFinal: boolean;
  stillWorking: boolean;
  investigation: Investigation | null;
}

/**
 * The live activity feed. While the real pipeline runs, steps tick off in
 * order (the slow web-search step holds a spinner); the moment the real
 * investigation returns, every remaining step flips to ✓ with its real
 * outcome — real source counts, real differences, real evidence.
 */
export default function ActivityFeed({
  feedDone,
  feedFinal,
  stillWorking,
  investigation,
}: ActivityFeedProps) {
  const complete = feedFinal && investigation;
  const workingIndex = !feedFinal ? Math.min(feedDone, FEED_PHASES.length) : -1;

  return (
    <div>
      <div className="flex items-center justify-between gap-3">
        <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
          {complete ? "Investigation complete" : "SourceTrail is investigating"}
        </p>
        {!complete ? (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-accent/40 bg-accent/10 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-widest text-accent">
            <span className="relative flex h-1.5 w-1.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-accent opacity-75" />
              <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-accent" />
            </span>
            live
          </span>
        ) : (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-accent/30 bg-accent/5 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-widest text-accent">
            ✓ done
          </span>
        )}
      </div>

      <ol aria-label="Investigation progress" className="mt-4">
        {FEED_PHASES.map((phase, i) => {
          const done = feedFinal ? true : i < feedDone;
          const working = !feedFinal && i === workingIndex;
          const pending = !feedFinal && i > workingIndex;
          const isSlow = phase.slow && working;
          const isLast = i === FEED_PHASES.length - 1;

          return (
            <li key={phase.id} className="flex gap-3">
              <div className="flex w-9 shrink-0 flex-col items-center">
                {done ? (
                  <motion.span
                    initial={{ scale: 0.4, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{
                      type: "spring",
                      stiffness: 420,
                      damping: 16,
                    }}
                    className="flex h-8 w-8 items-center justify-center rounded-full bg-accent text-xs font-bold text-background shadow-[0_0_16px_rgb(180_255_58_/_0.45)]"
                  >
                    ✓
                  </motion.span>
                ) : isSlow ? (
                  <span className="radar relative flex h-8 w-8 items-center justify-center">
                    <span className="relative z-10 flex h-3 w-3 items-center justify-center">
                      <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-accent opacity-60" />
                      <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-accent" />
                    </span>
                  </span>
                ) : working ? (
                  <span className="flex h-8 w-8 items-center justify-center">
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-accent border-t-transparent" />
                  </span>
                ) : (
                  <span className="flex h-8 w-8 items-center justify-center">
                    <span className="h-2.5 w-2.5 rounded-full bg-line" />
                  </span>
                )}
                {!isLast ? (
                  <span
                    className={`connector-draw mt-1 h-7 w-0.5 rounded-full ${
                      done ? "is-drawn bg-accent/60" : "bg-line/70"
                    }`}
                    aria-hidden="true"
                  />
                ) : null}
              </div>

              <div className="min-w-0 pb-6">
                <div
                  className={`rounded-2xl border px-4 py-3 transition-colors ${
                    done
                      ? "border-line bg-surface"
                      : isSlow
                        ? "border-accent/30 bg-accent/5"
                        : working
                          ? "border-line bg-surface"
                          : pending
                            ? "border-line bg-surface/40 opacity-50"
                            : ""
                  }`}
                >
                  <p className="text-sm font-medium text-foreground">
                    {done && investigation
                      ? phase.doneLabel(investigation)
                      : phase.label}
                  </p>
                  {isSlow ? (
                    <p className="mt-0.5 text-xs text-muted">
                      {stillWorking
                        ? "Still working — live web search is the slow part, not a failure."
                        : "Reverse-image search can take a minute."}
                    </p>
                  ) : null}
                </div>
              </div>
            </li>
          );
        })}
      </ol>

      {complete && investigation ? (
        <motion.p
          role="status"
          initial={{ opacity: 0, y: 8, filter: "blur(4px)" }}
          animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
          transition={{ type: "spring", stiffness: 260, damping: 20 }}
          className={`rounded-2xl border px-4 py-3 text-sm font-semibold ${
            feedSummary(investigation).tone === "warning"
              ? "border-warning/30 bg-warning/10 text-warning"
              : feedSummary(investigation).tone === "accent"
                ? "border-accent/30 bg-accent/10 text-accent"
                : "border-line bg-surface text-foreground"
          }`}
        >
          {feedSummary(investigation).text}
        </motion.p>
      ) : (
        <p className="mt-5 text-xs leading-relaxed text-muted">
          Every check above runs against live sources. SourceTrail never tells
          you what to believe — it shows you the trail.
        </p>
      )}
    </div>
  );
}
