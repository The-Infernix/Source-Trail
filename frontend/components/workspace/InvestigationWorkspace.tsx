"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";

import {
  clearStored,
  createInvestigation,
  getStoredInput,
  getStoredInvestigation,
  storeInvestigation,
  type InvestigationInput,
} from "@/lib/api";
import type { Investigation } from "@/lib/types";

import SourceIndependence from "@/components/trace/SourceIndependence";
import TrailFacts from "@/components/trace/TrailFacts";
import TrailJourney from "@/components/trace/TrailJourney";
import EvidenceGraph from "@/components/trace/EvidenceGraph";
import SearchDisclosure from "@/components/trace/SearchDisclosure";

import ActivityFeed, { FEED_PHASES } from "./ActivityFeed";
import AtAGlance from "./AtAGlance";
import ClaimComponents from "./ClaimComponents";
import ContextDrift from "./ContextDrift";
import DecideSection from "./DecideSection";
import EvidenceGroups from "./EvidenceGroups";
import MediaPanel from "./MediaPanel";
import Reveal from "@/components/motion/Reveal";
import UncertaintySection from "./UncertaintySection";
import WorkspaceNav from "./WorkspaceNav";

type Status = "loading" | "running" | "done" | "error";

function claimPreview(
  investigation: Investigation | null,
  input: InvestigationInput | null,
): string {
  if (investigation?.claim) return investigation.claim;
  if (input?.text?.trim()) return input.text.trim();
  if (input?.type === "url") return input.content;
  if (input?.type === "text") return input.content;
  if (input?.type === "screenshot") return "Your screenshot";
  if (input?.type === "image") return "Your image";
  return "Your submission";
}

function SectionHeading({
  eyebrow,
  title,
  subtitle,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
}) {
  return (
    <div className="mb-6">
      <p className="text-sm font-semibold uppercase tracking-widest text-accent">
        {eyebrow}
      </p>
      <h2 className="mt-1 text-2xl font-bold tracking-tight text-foreground">
        {title}
      </h2>
      <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">
        {subtitle}
      </p>
    </div>
  );
}

/**
 * The Investigation Workspace — one screen where the whole investigation
 * happens. The activity feed fills in as the real A→G pipeline runs; when it
 * lands, the Trace / Context / Evidence / Understand / Your Part sections
 * reveal themselves in place. No Next/Back, no ten steps.
 */
export default function InvestigationWorkspace() {
  const router = useRouter();
  const timers = useRef<ReturnType<typeof setTimeout>[]>([]);
  const [status, setStatus] = useState<Status>("loading");
  const [investigation, setInvestigation] = useState<Investigation | null>(
    null,
  );
  const [input, setInput] = useState<InvestigationInput | null>(null);
  const [feedDone, setFeedDone] = useState(0);
  const [feedFinal, setFeedFinal] = useState(false);
  const [stillWorking, setStillWorking] = useState(false);
  const [focusComponent, setFocusComponent] = useState<string | null>(null);

  function startRun(initial: InvestigationInput) {
    setStatus("running");
    setFeedDone(0);
    setFeedFinal(false);
    setStillWorking(false);
    timers.current.push(setTimeout(() => setFeedDone(1), 600));
    timers.current.push(setTimeout(() => setFeedDone(2), 1400));
    timers.current.push(setTimeout(() => setFeedDone(3), 2400));
    timers.current.push(
      setTimeout(() => setStillWorking(true), 30_000),
    );
    createInvestigation(initial)
      .then((inv) => {
        storeInvestigation(inv);
        setInvestigation(inv);
        setFeedDone(FEED_PHASES.length);
        setFeedFinal(true);
        setStillWorking(false);
        setStatus("done");
      })
      .catch(() => setStatus("error"));
  }

  useEffect(() => {
    // Run in a microtask so the first render stays "loading" (server and
    // client agree) and every setState happens outside the effect body.
    const scheduled = timers.current;
    Promise.resolve().then(() => {
      const stored = getStoredInvestigation();
      if (stored) {
        setInvestigation(stored);
        setInput(getStoredInput());
        setFeedDone(FEED_PHASES.length);
        setFeedFinal(true);
        setStatus("done");
        return;
      }
      const storedInput = getStoredInput();
      if (!storedInput) {
        setStatus("error");
        return;
      }
      setInput(storedInput);
      startRun(storedInput);
    });
    return () => scheduled.forEach((t) => clearTimeout(t));
  }, []);

  // Land on the requested section when the workspace completes and the
  // sections exist in the DOM (deep links like #question / #decide, plus the
  // legacy anchors #context/#evidence/#understand/#your-part which now point
  // at the renamed five-experience sections).
  useEffect(() => {
    if (status !== "done") return;
    const legacyMap: Record<string, string> = {
      context: "compare",
      evidence: "connect",
      understand: "question",
      "your-part": "decide",
    };
    const hash = window.location.hash;
    if (!hash) return;
    const raw = hash.slice(1);
    const target = legacyMap[raw] ?? raw;
    const section = document.getElementById(target);
    if (section) {
      requestAnimationFrame(() =>
        section.scrollIntoView({ behavior: "smooth", block: "start" }),
      );
    }
  }, [status]);

  function retry() {
    const storedInput = getStoredInput();
    if (!storedInput) return;
    startRun(storedInput);
  }

  function newInvestigation() {
    clearStored();
    router.push("/investigate");
  }

  const claim = claimPreview(investigation, input);
  const noInput = !getStoredInput() && !getStoredInvestigation();

  // A selected claim component focuses the Compare section on its dimension
  // (e.g. "date" highlights the Date drift row). Image-identity components
  // have no comparison row and simply leave Compare unfiltered.
  const focusedDimension =
    focusComponent && investigation?.claimComponents
      ? (investigation.claimComponents.find((c) => c.id === focusComponent)
          ?.dimension ?? null)
      : null;
  const originNode =
    investigation?.graph?.nodes.find(
      (n) => n.kind === "origin" && !n.current,
    ) ?? null;

  if (status === "loading") {
    return (
      <div
        role="status"
        aria-live="polite"
        className="mx-auto w-full max-w-xl py-16"
      >
        <div className="h-1 w-full overflow-hidden rounded-full bg-line">
          <div className="h-full w-full animate-pulse rounded-full bg-accent" />
        </div>
        <p className="mt-4 text-sm text-muted">Preparing your workspace…</p>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div role="alert" className="mx-auto w-full max-w-xl py-8">
        <div className="rounded-2xl border border-warning/30 bg-warning/10 p-6">
          <p className="text-sm font-semibold text-warning">
            {noInput
              ? "There's nothing to trace yet."
              : "The investigation could not be completed."}
          </p>
          <p className="mt-1 text-sm text-warning/90">
            {noInput
              ? "Start an investigation and the workspace will appear here."
              : "The backend may be unreachable or timed out. You can try again."}
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            {noInput ? (
              <button
                type="button"
                onClick={() => router.push("/investigate")}
                className="inline-flex h-10 items-center justify-center rounded-full bg-warning px-5 text-sm font-semibold text-background transition-colors hover:bg-warning/90 active:scale-[0.98]"
              >
                Start an investigation
              </button>
            ) : (
              <>
                <button
                  type="button"
                  onClick={retry}
                  className="inline-flex h-10 items-center justify-center rounded-full bg-warning px-5 text-sm font-semibold text-background transition-colors hover:bg-warning/90 active:scale-[0.98]"
                >
                  Try again
                </button>
                <button
                  type="button"
                  onClick={newInvestigation}
                  className="inline-flex h-10 items-center justify-center rounded-full border border-line bg-surface px-5 text-sm font-semibold text-foreground transition-colors hover:border-white/25 active:scale-[0.98]"
                >
                  New investigation
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    );
  }

  const running = status === "running";

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <p className="text-sm font-semibold uppercase tracking-widest text-accent">
            {running ? "Investigating" : "Investigation complete"}
          </p>
          <h1 className="mt-2 max-w-2xl text-2xl font-bold leading-tight tracking-tight text-foreground sm:text-3xl">
            “{claim}”
          </h1>
        </div>
        <div className="flex shrink-0 items-center gap-3">
          {running ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-accent/40 bg-accent/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-accent">
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-accent opacity-75" />
                <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-accent" />
              </span>
              live
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-accent/30 bg-accent/5 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-accent">
              ✓ complete
            </span>
          )}
          <button
            type="button"
            onClick={newInvestigation}
            className="inline-flex h-9 items-center justify-center rounded-full border border-line bg-surface px-4 text-xs font-semibold text-foreground transition-colors hover:border-white/25 active:scale-[0.98]"
          >
            New investigation
          </button>
        </div>
      </div>

      {running ? (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
          className="mt-8 grid gap-8 md:grid-cols-5"
        >
          <div className="md:col-span-2">
            <MediaPanel input={input} />
          </div>
          <div className="md:col-span-3">
            <ActivityFeed
              feedDone={feedDone}
              feedFinal={feedFinal}
              stillWorking={stillWorking}
              investigation={investigation}
            />
          </div>
        </motion.div>
      ) : investigation ? (
        <>
          <Reveal>
            <div className="mt-8">
              <AtAGlance investigation={investigation} />
            </div>
          </Reveal>

          <div className="mt-8 rounded-3xl border border-line bg-surface p-5 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-[10px] font-bold uppercase tracking-widest text-accent">
                Claim decomposition
              </p>
              <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
                each part is investigable on its own
              </p>
            </div>
            <p className="mt-1 text-sm leading-relaxed text-muted">
              The claim is not one sentence to accept or reject. Select a part
              to focus the comparison below on it.
            </p>
            <div className="mt-4">
              <ClaimComponents
                components={investigation.claimComponents ?? []}
                selected={focusComponent}
                onSelect={setFocusComponent}
              />
            </div>
          </div>

          <div className="mt-8">
            <ActivityFeed
              feedDone={feedDone}
              feedFinal={feedFinal}
              stillWorking={stillWorking}
              investigation={investigation}
            />
          </div>

          <div className="mt-10">
            <WorkspaceNav />
          </div>

          <Reveal>
            <section id="trace" className="scroll-mt-40 pt-14">
            <SectionHeading
              eyebrow="01 · Trace"
              title="Where did this come from?"
              subtitle="SourceTrail searched the web and walked the information backwards — from the viral post to the earliest appearance it could find."
            />
            {investigation.contextStatus === "INSUFFICIENT" ? (
              <div className="mb-6 rounded-2xl border border-warning/30 bg-warning/10 p-4 text-sm text-warning">
                <span className="font-semibold">Discovery only.</span> No
                discovered source could be verified as the same media, so the
                graph below shows what was found — not a confirmed origin.
              </div>
            ) : null}
            <div className="space-y-6">
              <div className="rounded-3xl border border-line bg-surface p-6">
                <div className="flex items-center justify-between gap-3">
                  <h3 className="font-semibold text-foreground">The evidence graph</h3>
                  {originNode ? (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-accent/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-accent">
                      <span aria-hidden="true">✓</span>
                      origin verified
                    </span>
                  ) : (
                    <span className="rounded-full bg-accent/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-accent">
                      earliest → your post
                    </span>
                  )}
                </div>
                <p className="mt-2 text-sm leading-relaxed text-muted">
                  Every node is a provenance stop; every connection is an
                  evidence-backed relationship. Select a node to open its
                  evidence.
                </p>
                <div className="mt-6">
                  <EvidenceGraph investigation={investigation} />
                </div>
              </div>

              <div className="rounded-3xl border border-line bg-surface p-6">
                <h3 className="font-semibold text-foreground">
                  How the media travelled
                </h3>
                <div className="mt-4">
                  <TrailJourney investigation={investigation} />
                </div>
              </div>

              <div className="rounded-3xl border border-line bg-surface p-6">
                <h3 className="font-semibold text-foreground">
                  What the trail shows
                </h3>
                <div className="mt-4">
                  <TrailFacts investigation={investigation} />
                </div>
              </div>

              <SearchDisclosure investigation={investigation} />
            </div>
          </section>
          </Reveal>

          <Reveal>
            <section id="compare" className="scroll-mt-40 pt-20">
            <SectionHeading
              eyebrow="02 · Compare"
              title="What changed?"
              subtitle="The earliest verified version versus the post you saw — dimension by dimension, with the specific kind of drift each one showed."
            />
            <ContextDrift
              investigation={investigation}
              focusDimension={focusedDimension}
            />
          </section>
          </Reveal>

          <Reveal>
            <section id="connect" className="scroll-mt-40 pt-20">
            <SectionHeading
              eyebrow="03 · Connect"
              title="Which sources are actually independent?"
              subtitle="Many copies of one source are not many independent confirmations. SourceTrail shows the real evidence structure."
            />
            <div className="space-y-6">
              <div className="rounded-3xl border border-line bg-surface p-6">
                <p className="text-sm leading-relaxed text-muted">
                  {investigation.sourceIndependence.conclusion}
                </p>
                <div className="mt-5">
                  <SourceIndependence
                    sourceIndependence={investigation.sourceIndependence}
                  />
                </div>
              </div>
              <div className="rounded-3xl border border-line bg-surface p-6">
                <h3 className="font-semibold text-foreground">
                  The evidence, organized
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">
                  Findings are grouped by their role — never a raw
                  search-result dump.
                </p>
                <div className="mt-4">
                  <EvidenceGroups investigation={investigation} />
                </div>
              </div>
            </div>
          </section>
          </Reveal>

          <Reveal>
            <section id="question" className="scroll-mt-40 pt-20">
            <SectionHeading
              eyebrow="04 · Question"
              title="What remains uncertain?"
              subtitle="What SourceTrail verified, what it could not, what could change the trail — and what it will never claim."
            />
            <UncertaintySection investigation={investigation} />
          </section>
          </Reveal>

          <Reveal>
            <section id="decide" className="scroll-mt-40 pt-20 pb-4">
            <SectionHeading
              eyebrow="05 · Decide"
              title="What do YOU think?"
              subtitle="One evidence-backed next action — and a place to record your own reading of the evidence."
            />
            <DecideSection investigation={investigation} />
          </section>
          </Reveal>
        </>
      ) : null}
    </div>
  );
}
