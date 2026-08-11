"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  createInvestigation,
  getStoredInput,
  getStoredInvestigation,
  isDemoInvestigation,
  mockInvestigation,
  storeInvestigation,
} from "@/lib/api";
import type { Investigation } from "@/lib/types";

const phases = [
  {
    label: "Receiving content",
    summary: () => "Content received",
  },
  {
    label: "Extracting claim",
    summary: (inv: Investigation) =>
      `Claim identified · ${inv.entities.length} entit${
        inv.entities.length === 1 ? "y" : "ies"
      }`,
  },
  {
    label: "Discovering sources",
    summary: (inv: Investigation) =>
      `${inv.sourceIndependence.posts.length} source(s) discovered`,
  },
  {
    label: "Building source trail",
    summary: (inv: Investigation) => `${inv.trail.length} step(s) on the trail`,
  },
  {
    label: "Comparing context",
    summary: (inv: Investigation) => `${inv.changes.length} change(s) found`,
  },
  {
    label: "Verifying evidence",
    summary: (inv: Investigation) =>
      `${evidenceCount(inv)} evidence item(s) organized`,
  },
];

function evidenceCount(inv: Investigation): number {
  return (
    inv.evidence.primary.length +
    inv.evidence.supporting.length +
    inv.evidence.conflicting.length
  );
}

type Status = "loading" | "running" | "demo" | "done" | "error";

export default function InvestigationProgress() {
  const router = useRouter();
  const started = useRef(false);
  const [status, setStatus] = useState<Status>("loading");
  const [investigation, setInvestigation] = useState<Investigation | null>(null);
  const [demoStep, setDemoStep] = useState(0);

  useEffect(() => {
    if (started.current) return;
    started.current = true;

    // Run in a microtask so the first render stays "loading" (server and
    // client agree) and every setState happens outside the effect body.
    Promise.resolve().then(() => {
      const stored = getStoredInvestigation();
      if (stored) {
        if (isDemoInvestigation(stored)) {
          setStatus("demo");
        } else {
          setInvestigation(stored);
          setStatus("done");
        }
        return;
      }

      const input = getStoredInput();
      if (!input) {
        setStatus("error");
        return;
      }

      setStatus("running");
      createInvestigation(input)
        .then((inv) => {
          storeInvestigation(inv);
          setInvestigation(inv);
          setStatus("done");
        })
        .catch(() => setStatus("error"));
    });
  }, []);

  useEffect(() => {
    if (status !== "demo") return;
    if (demoStep >= phases.length) return;
    const t = setTimeout(() => setDemoStep((s) => s + 1), 650);
    return () => clearTimeout(t);
  }, [status, demoStep]);

  if (status === "loading") {
    return (
      <div className="mx-auto w-full max-w-xl">
        <div className="flex h-1.5 w-full overflow-hidden rounded-full bg-stone-200">
          <div className="h-full w-full animate-pulse rounded-full bg-orange-600" />
        </div>
        <p className="mt-4 text-sm text-stone-500">Preparing…</p>
      </div>
    );
  }

  if (status === "running") {
    return (
      <div className="mx-auto w-full max-w-xl">
        <div className="flex items-end justify-between">
          <p className="text-sm font-semibold text-stone-500">
            Running the investigation…
          </p>
          <span className="rounded-full bg-orange-100 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-orange-700">
            live engine
          </span>
        </div>
        <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-stone-200">
          <div className="h-full w-1/3 animate-pulse rounded-full bg-orange-600" />
        </div>
        <p className="mt-2 text-xs text-stone-500">
          The engine queries live search providers — this can take a minute.
        </p>

        <ul className="mt-8 space-y-2.5">
          {phases.map((phase, i) => (
            <li
              key={phase.label}
              className="flex items-center gap-3 rounded-xl border border-stone-200 bg-white px-4 py-3 text-stone-400"
            >
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-stone-100 text-xs font-bold text-stone-400">
                {i + 1}
              </span>
              <p className="text-sm font-medium">{phase.label}</p>
            </li>
          ))}
        </ul>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="mx-auto w-full max-w-xl">
        <div className="rounded-2xl border border-amber-300 bg-amber-50 p-5">
          <p className="text-sm font-semibold text-amber-900">
            The investigation could not be completed.
          </p>
          <p className="mt-1 text-sm text-amber-800">
            The backend may be unreachable, or it returned no usable sources.
            You can go back and edit the input, or retry.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => router.push("/investigate")}
              className="inline-flex h-10 items-center justify-center rounded-full bg-amber-900 px-5 text-sm font-semibold text-amber-50 transition-colors hover:bg-amber-950"
            >
              Back to input
            </button>
            <button
              type="button"
              onClick={() => {
                const input = getStoredInput();
                if (!input) return;
                setStatus("running");
                createInvestigation(input)
                  .then((inv) => {
                    storeInvestigation(inv);
                    setInvestigation(inv);
                    setStatus("done");
                  })
                  .catch(() => setStatus("error"));
              }}
              className="inline-flex h-10 items-center justify-center rounded-full border border-amber-400 bg-white px-5 text-sm font-semibold text-amber-900 transition-colors hover:bg-amber-100"
            >
              Try again
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (status === "done" && investigation) {
    return (
      <div className="mx-auto w-full max-w-xl">
        <div className="flex items-end justify-between">
          <p className="text-sm font-semibold text-emerald-700">
            Context investigation complete
          </p>
          <p className="text-2xl font-bold tabular-nums text-emerald-600">100%</p>
        </div>
        <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-stone-200">
          <div className="h-full w-full rounded-full bg-emerald-600" />
        </div>

        <ul className="mt-8 space-y-2.5">
          {phases.map((phase) => (
            <li
              key={phase.label}
              className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50/60 px-4 py-3"
            >
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-xs font-bold text-white">
                ✓
              </span>
              <div className="min-w-0">
                <p className="text-sm font-semibold text-emerald-900">
                  {phase.summary(investigation)}
                </p>
                <p className="text-xs text-stone-500">{phase.label}</p>
              </div>
            </li>
          ))}
        </ul>

        <button
          type="button"
          onClick={() => router.push("/investigate/trace")}
          className="mt-6 inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-orange-600 px-6 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-orange-700"
        >
          View SourceTrail
          <span aria-hidden="true">→</span>
        </button>
      </div>
    );
  }

  // Demo mode: animated walkthrough of the bundled mock investigation.
  const demoDone = demoStep >= phases.length;
  const demoInvestigation = getStoredInvestigation() ?? mockInvestigation;
  return (
    <div className="mx-auto w-full max-w-xl">
      <div className="flex items-end justify-between">
        <p className="text-sm font-semibold text-stone-500">
          {demoDone ? "Investigation complete" : "Tracing this claim…"}
        </p>
        <p className="text-2xl font-bold tabular-nums text-orange-600">
          {Math.round((demoStep / phases.length) * 100)}%
        </p>
      </div>
      <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-stone-200">
        <div
          className="h-full rounded-full bg-orange-600 transition-all duration-500"
          style={{ width: `${(demoStep / phases.length) * 100}%` }}
        />
      </div>
      <p className="mt-2 text-xs text-stone-500">
        Demo mode — showing the bundled sample investigation. Turn on{" "}
        <code className="font-mono">REAL_ENGINE</code> for live web results.
      </p>

      <ul className="mt-8 space-y-2.5">
        {phases.map((phase, i) => {
          const state =
            i < demoStep ? "done" : i === demoStep ? "active" : "pending";
          return (
            <li
              key={phase.label}
              className={`flex items-center gap-3 rounded-xl border px-4 py-3 transition-colors ${
                state === "pending"
                  ? "border-stone-200 bg-white text-stone-400"
                  : "border-orange-200 bg-orange-50/60 text-stone-800"
              }`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  state === "done"
                    ? "bg-orange-600 text-white"
                    : state === "active"
                      ? "bg-orange-100 text-orange-700"
                      : "bg-stone-100 text-stone-400"
                }`}
              >
                {state === "done" ? "✓" : i + 1}
              </span>
              <div className="min-w-0">
                <p className="text-sm font-medium">
                  {state === "done"
                    ? phase.summary(demoInvestigation)
                    : phase.label}
                </p>
                {state === "active" ? (
                  <p className="text-xs text-stone-500">
                    <span className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-orange-500 border-t-transparent align-[-2px]" />
                    {"  working…"}
                  </p>
                ) : null}
              </div>
            </li>
          );
        })}
      </ul>

      {demoDone ? (
        <button
          type="button"
          onClick={() => router.push("/investigate/trace")}
          className="mt-6 inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-orange-600 px-6 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-orange-700"
        >
          View SourceTrail
          <span aria-hidden="true">→</span>
        </button>
      ) : null}
    </div>
  );
}
