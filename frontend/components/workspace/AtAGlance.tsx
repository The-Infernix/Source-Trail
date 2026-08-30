"use client";

import type { Investigation } from "@/lib/types";

function countEvidence(inv: Investigation): number {
  return (
    inv.evidence.primary.length +
    inv.evidence.supporting.length +
    inv.evidence.conflicting.length
  );
}

interface StatProps {
  icon: string;
  label: string;
  value: string;
  sub?: string;
}

function Stat({ icon, label, value, sub }: StatProps) {
  return (
    <div className="flex items-start gap-3">
      <span
        aria-hidden="true"
        className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-background/40 text-base"
      >
        {icon}
      </span>
      <div className="min-w-0">
        <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
          {label}
        </p>
        <p className="mt-1 text-sm font-semibold leading-snug text-foreground">
          {value}
        </p>
        {sub ? (
          <p className="mt-0.5 text-xs leading-relaxed text-muted">{sub}</p>
        ) : null}
      </div>
    </div>
  );
}

/**
 * AT A GLANCE — the headline of the whole investigation, rendered before any
 * section so the outcome lands immediately: where the media came from, whether
 * the context changed, how much evidence was organized, and how much the
 * engine could actually verify. Never a truth verdict — always the observable
 * result of the A→G pipeline.
 */
export default function AtAGlance({
  investigation,
}: {
  investigation: Investigation;
}) {
  const compared = investigation.contextStatus === "COMPARED";
  const changeCount = investigation.changes.length;
  const origin =
    investigation.graph?.nodes.find(
      (n) => n.kind === "origin" && !n.current,
    ) ?? null;
  const evidenceTotal = countEvidence(investigation);
  const primary = investigation.evidence.primary.length;
  const supporting = investigation.evidence.supporting.length;
  const conflicting = investigation.evidence.conflicting.length;
  const verified = investigation.checklist?.verified.length ?? 0;
  const notVerified = investigation.checklist?.notVerified.length ?? 0;

  const contextValue = !compared
    ? "Not compared"
    : changeCount > 0
      ? "Context changed"
      : "Context consistent";
  const contextSub = !compared
    ? "No verified origin to compare against"
    : changeCount > 0
      ? `${changeCount} dimension${changeCount === 1 ? "" : "s"} differed`
      : "No dimension differed between versions";

  return (
    <div
      className={`rounded-3xl border p-5 sm:p-6 ${
        compared
          ? "border-accent/40 bg-accent/10"
          : "border-warning/30 bg-warning/10"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p
          className={`text-[10px] font-bold uppercase tracking-widest ${
            compared ? "text-accent" : "text-warning"
          }`}
        >
          At a glance
        </p>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[10px] font-bold uppercase tracking-widest ${
            compared
              ? "border-accent/30 bg-accent/5 text-accent"
              : "border-warning/30 bg-warning/5 text-warning"
          }`}
        >
          {compared
            ? changeCount > 0
              ? `${changeCount} change${changeCount === 1 ? "" : "s"} found`
              : "context consistent"
            : "discovery only"}
        </span>
      </div>

      <div className="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          icon="📍"
          label="Origin"
          value={origin ? origin.label : "Not verified"}
          sub={
            origin
              ? [origin.domain, origin.published].filter(Boolean).join(" · ")
              : compared
                ? undefined
                : "No source matched the same media"
          }
        />
        <Stat
          icon="🧩"
          label="Context"
          value={contextValue}
          sub={contextSub}
        />
        <Stat
          icon="🧾"
          label="Evidence"
          value={`${evidenceTotal} item${evidenceTotal === 1 ? "" : "s"}`}
          sub={`${primary} primary · ${supporting} supporting · ${conflicting} conflicting`}
        />
        <Stat
          icon="✓"
          label="Checklist"
          value={`${verified} verified · ${notVerified} not verified`}
          sub={
            compared
              ? "What the engine could confirm vs what it couldn't"
              : "Origin could not be established"
          }
        />
      </div>
    </div>
  );
}
