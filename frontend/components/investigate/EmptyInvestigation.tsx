"use client";

import Link from "next/link";

/**
 * Shown on step screens when there is no investigation for this session.
 *
 * Step content is only rendered for an investigation the user actually
 * started — never for a silent fallback.
 */
export default function EmptyInvestigation() {
  return (
    <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-14 sm:px-6">
      <div className="rounded-2xl border border-dashed border-line bg-surface p-10 text-center">
        <p className="text-4xl" aria-hidden="true">
          🔎
        </p>
        <h1 className="mt-4 text-2xl font-bold tracking-tight text-foreground">
          No investigation here yet
        </h1>
        <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-muted">
          This screen shows the trail for the media you submitted. Start an
          investigation and the results will appear here.
        </p>
        <Link
          href="/investigate"
          className="mt-6 inline-flex h-11 items-center justify-center gap-2 rounded-full bg-accent px-6 text-sm font-semibold text-background shadow-sm transition-colors hover:bg-accent/90 active:scale-[0.98]"
        >
          Start an investigation
          <span aria-hidden="true">→</span>
        </Link>
      </div>
    </main>
  );
}
