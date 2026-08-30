"use client";

import { useState } from "react";
import { getStoredDecision, storeDecision } from "@/lib/api";
import YourPartSection from "./YourPartSection";
import type { Investigation } from "@/lib/types";

const STANCES = [
  {
    key: "context_changed",
    label: "Context changed",
    hint: "The media travelled, but its story was re-told with a different context.",
  },
  {
    key: "claim_supported",
    label: "Claim appears supported",
    hint: "The evidence lines up with the context the claim describes.",
  },
  {
    key: "evidence_conflicts",
    label: "Evidence conflicts",
    hint: "Different sources point in different directions.",
  },
  {
    key: "not_enough",
    label: "Not enough information",
    hint: "The trail is too thin, or too much is unknown, to decide.",
  },
];

/**
 * DECIDE — the last stop. SourceTrail shows its evidence and then hands the
 * judgment to the user. This is a personal reflection workspace: the decision
 * and reasoning are stored only in this browser session and are never graded
 * by the platform. There is deliberately no "correct" answer shown.
 */
export default function DecideSection({
  investigation,
}: {
  investigation: Investigation;
}) {
  const [savedDecision] = useState(() => getStoredDecision());
  const [stance, setStance] = useState<string>(savedDecision?.stance ?? "");
  const [reasoning, setReasoning] = useState<string>(
    savedDecision?.reasoning ?? "",
  );
  const [saved, setSaved] = useState<boolean>(savedDecision !== null);

  function save() {
    storeDecision({ stance, reasoning });
    setSaved(true);
  }

  return (
    <div className="space-y-6">
      <YourPartSection investigation={investigation} />

      <div className="rounded-3xl border border-line bg-surface p-6">
        <p className="text-[10px] font-bold uppercase tracking-widest text-accent">
          You decide
        </p>
        <h3 className="mt-1 text-xl font-bold tracking-tight text-foreground">
          What do you think is happening?
        </h3>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">
          After seeing the trail, the drift and the unknowns — your read of the
          evidence. This is a personal reflection workspace: it is stored only
          in this browser for this session, and SourceTrail never grades your
          reasoning against a right answer.
        </p>

        <div className="mt-5 grid gap-3 sm:grid-cols-2" role="radiogroup" aria-label="Your assessment of the evidence">
          {STANCES.map((option) => {
            const active = stance === option.key;
            return (
              <button
                key={option.key}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => setStance(option.key)}
                className={`rounded-2xl border p-4 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${
                  active
                    ? "border-accent/60 bg-accent/10"
                    : "border-line bg-background/40 hover:border-white/25"
                }`}
              >
                <span
                  className={`flex items-center gap-2 text-sm font-semibold ${
                    active ? "text-accent" : "text-foreground"
                  }`}
                >
                  <span
                    aria-hidden="true"
                    className={`flex h-4 w-4 items-center justify-center rounded-full border ${
                      active ? "border-accent" : "border-line"
                    }`}
                  >
                    {active ? (
                      <span className="h-2 w-2 rounded-full bg-accent" />
                    ) : null}
                  </span>
                  {option.label}
                </span>
                <span className="mt-1.5 block pl-6 text-xs leading-relaxed text-muted">
                  {option.hint}
                </span>
              </button>
            );
          })}
        </div>

        <div className="mt-5">
          <label
            htmlFor="decide-reasoning"
            className="text-xs font-semibold uppercase tracking-widest text-muted"
          >
            Explain your reasoning
          </label>
          <textarea
            id="decide-reasoning"
            value={reasoning}
            onChange={(e) => {
              setReasoning(e.target.value);
              setSaved(false);
            }}
            rows={4}
            placeholder="Which evidence led you here? What is still uncertain for you?"
            className="mt-2 w-full resize-none rounded-2xl border border-line bg-background/60 px-4 py-3 text-sm leading-relaxed text-foreground outline-none placeholder:text-muted focus:border-accent"
          />
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-muted">
            {saved
              ? "✓ Saved in this browser for this session."
              : "Nothing is sent anywhere — you decide what happens to it."}
          </p>
          <button
            type="button"
            onClick={save}
            disabled={!stance && !reasoning.trim()}
            className="inline-flex h-10 items-center justify-center rounded-full bg-accent px-5 text-sm font-bold text-background transition-colors hover:bg-accent/90 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
          >
            Save my decision
          </button>
        </div>
      </div>
    </div>
  );
}
