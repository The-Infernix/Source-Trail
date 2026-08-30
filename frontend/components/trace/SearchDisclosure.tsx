"use client";

import { useState } from "react";
import type { Investigation } from "@/lib/types";

/**
 * Search transparency — how the engine searched, so the user can inspect and
 * learn from it. Nothing is hidden: the generated queries, the providers that
 * answered, and any fallbacks or notes. Collapsed by default to keep the
 * workspace calm.
 */
export default function SearchDisclosure({
  investigation,
}: {
  investigation: Investigation;
}) {
  const search = investigation.search;
  const [open, setOpen] = useState(false);

  if (!search) {
    return (
      <p className="text-xs italic text-muted">
        Search details are available for new investigations.
      </p>
    );
  }

  const resultBits = [
    search.sourceCount > 0 ? `${search.sourceCount} source(s) found` : null,
    search.imageMatchCount > 0
      ? `${search.imageMatchCount} reverse-image match(es)`
      : null,
    search.providers.length > 0
      ? `via ${search.providers.join(", ")}`
      : null,
  ].filter(Boolean);

  return (
    <div className="rounded-3xl border border-line bg-surface p-5">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-3 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
      >
        <span className="text-sm font-semibold text-foreground">
          How SourceTrail searched
        </span>
        <span
          aria-hidden="true"
          className={`shrink-0 text-[10px] font-bold uppercase tracking-widest text-accent transition-transform ${
            open ? "rotate-90" : ""
          }`}
        >
          →
        </span>
      </button>

      {resultBits.length > 0 ? (
        <p className="mt-2 text-xs leading-relaxed text-muted">
          {resultBits.join(" · ")}
        </p>
      ) : null}

      {open ? (
        <div className="mt-4 space-y-4 border-t border-line pt-4">
          {search.queries.length > 0 ? (
            <div>
              <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
                Queries generated from the claim
              </p>
              <ul className="mt-2 space-y-1.5">
                {search.queries.map((query, i) => (
                  <li
                    key={i}
                    className="rounded-lg border border-line bg-background/40 px-3 py-2 font-mono text-xs text-foreground/90"
                  >
                    “{query}”
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {search.notes.length > 0 ? (
            <div>
              <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
                Provider notes &amp; fallbacks
              </p>
              <ul className="mt-2 space-y-1.5">
                {search.notes.map((note, i) => (
                  <li
                    key={i}
                    className="rounded-lg border border-warning/20 bg-warning/[0.04] px-3 py-2 text-xs leading-relaxed text-muted"
                  >
                    {note}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          <p className="text-xs italic leading-relaxed text-muted">
            Every result is a candidate, not a confirmation. The trail section
            above shows which candidates could be connected to the same media,
            and with what evidence.
          </p>
        </div>
      ) : null}
    </div>
  );
}
