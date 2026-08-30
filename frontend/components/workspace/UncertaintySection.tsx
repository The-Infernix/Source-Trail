"use client";

import { useMemo } from "react";
import type { Investigation } from "@/lib/types";

/**
 * QUESTION — what remains uncertain. Everything here is grounded in the
 * engine's own checklist and uncertainties; nothing is invented. The
 * counter-evidence card only lists what a genuinely new source would need to
 * show to change the trail, derived from what is currently unknown.
 */
export default function UncertaintySection({
  investigation,
}: {
  investigation: Investigation;
}) {
  const checklist = investigation.checklist ?? {
    verified: [],
    notVerified: [],
  };

  const uncertainties = useMemo(() => {
    const seen = new Set<string>();
    const items: string[] = [];
    for (const item of checklist.notVerified) {
      if (!seen.has(item.text)) {
        seen.add(item.text);
        items.push(item.text);
      }
    }
    for (const u of investigation.guidance?.uncertainties ?? []) {
      if (!seen.has(u)) {
        seen.add(u);
        items.push(u);
      }
    }
    return items;
  }, [checklist.notVerified, investigation.guidance]);

  const claimedDate = investigation.currentContext.date;
  const counterEvidence = investigation.intelligence?.counterEvidence ?? [];
  const whatCouldChange = useMemo(() => {
    const points: string[] = [];
    if (investigation.contextStatus === "INSUFFICIENT") {
      points.push(
        "A source verified as showing the same media — which would let the engine compare its context.",
      );
    }
    if (investigation.changes.length > 0) {
      points.push(
        "An independent, dated source showing the media in its claimed context" +
          (claimedDate ? ` (around ${claimedDate})` : ""),
      );
    }
    if (uncertainties.length === 0 && points.length === 0) {
      points.push(
        "A reliable source that documents the claim itself — context matching does not verify facts.",
      );
    }
    return points;
  }, [investigation, uncertainties.length, claimedDate]);

  return (
    <div className="space-y-6">
      {checklist.verified.length > 0 ? (
        <div className="rounded-3xl border border-line bg-surface p-6">
          <h3 className="font-semibold text-foreground">What we verified</h3>
          <ul className="mt-4 space-y-3">
            {checklist.verified.map((item, i) => (
              <li key={i} className="flex gap-3">
                <span
                  aria-hidden="true"
                  className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent text-[10px] font-bold text-background"
                >
                  ✓
                </span>
                <div className="min-w-0">
                  <p className="text-sm leading-relaxed text-foreground">
                    {item.text}
                  </p>
                  {item.evidence.length > 0 ? (
                    <p className="mt-1 text-xs text-muted">
                      {item.evidence.join(" · ")}
                    </p>
                  ) : null}
                </div>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      <div className="rounded-3xl border border-warning/30 bg-warning/[0.06] p-6">
        <h3 className="font-semibold text-warning">
          What we could not verify
        </h3>
        {uncertainties.length > 0 ? (
          <ul className="mt-4 space-y-3">
            {uncertainties.map((text, i) => (
              <li key={i} className="flex gap-3">
                <span
                  aria-hidden="true"
                  className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-warning/40 text-[10px] font-bold text-warning"
                >
                  ?
                </span>
                <p className="text-sm leading-relaxed text-warning/90">
                  {text}
                </p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-sm leading-relaxed text-warning/90">
            The engine found no explicit unknown to list for this
            investigation — but “no unknown recorded” is not the same as “all
            is known”.
          </p>
        )}
      </div>

      <div className="rounded-3xl border border-info/30 bg-info/[0.06] p-6">
        <p className="text-[10px] font-bold uppercase tracking-widest text-info">
          What could change this trail
        </p>
        <p className="mt-3 text-sm leading-relaxed text-muted">
          These are the kinds of sources that would give the trail new
          information. None is known to exist from the current evidence — they
          are what to look for, not claims that they exist.
        </p>
        <ul className="mt-4 space-y-2">
          {whatCouldChange.map((point, i) => (
            <li
              key={i}
              className="flex items-start gap-2.5 rounded-xl border border-line bg-background/40 px-4 py-3 text-sm leading-relaxed text-foreground/90"
            >
              <span
                aria-hidden="true"
                className="mt-0.5 text-info"
              >
                ➤
              </span>
              {point}
            </li>
          ))}
        </ul>
      </div>

      {counterEvidence.length > 0 ? (
        <div className="rounded-3xl border border-info/30 bg-info/[0.06] p-6">
          <div className="flex items-center justify-between gap-3">
            <p className="text-[10px] font-bold uppercase tracking-widest text-info">
              Evidence that could change this trail
            </p>
            <span className="rounded-full bg-info/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-info">
              {counterEvidence.length} target{counterEvidence.length === 1 ? "" : "s"}
            </span>
          </div>
          <p className="mt-3 text-sm leading-relaxed text-muted">
            Each of these is a concrete thing to look for, derived from the
            gaps in this investigation. None is known to exist from the current
            evidence — finding one could change the trail. They are search
            targets, never claims.
          </p>
          <ul className="mt-4 space-y-3">
            {counterEvidence.map((item) => (
              <li
                key={item.id}
                className="rounded-2xl border border-line bg-background/40 p-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <p className="text-sm font-semibold leading-snug text-foreground">
                    {item.title}
                  </p>
                  <span className="shrink-0 rounded-full border border-line bg-surface-2 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-widest text-muted">
                    not yet located
                  </span>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-muted">
                  {item.why}
                </p>
                <p className="mt-2 text-[11px] leading-relaxed text-muted/80">
                  <span className="font-semibold uppercase tracking-widest">
                    basis:{" "}
                  </span>
                  {item.basis}
                </p>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {investigation.guidance?.guidedQuestion ? (
        <div className="rounded-3xl border border-line bg-surface p-6">
          <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
            The question that&apos;s yours to answer
          </p>
          <p className="mt-3 text-lg font-semibold leading-snug text-foreground">
            {investigation.guidance.guidedQuestion}
          </p>
        </div>
      ) : null}

      {investigation.guidance?.boundary ? (
        <div className="rounded-3xl border border-line bg-surface-2 p-6">
          <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
            What this means — and what SourceTrail will never claim
          </p>
          <p className="mt-3 font-semibold leading-relaxed text-foreground">
            {investigation.guidance.boundary.no_verdict}
          </p>
          <p className="mt-2 text-sm leading-relaxed text-muted">
            {investigation.guidance.boundary.no_intent}
          </p>
          <p className="mt-2 text-sm leading-relaxed text-muted">
            {investigation.guidance.boundary.significance_is_yours}
          </p>
        </div>
      ) : null}
    </div>
  );
}
