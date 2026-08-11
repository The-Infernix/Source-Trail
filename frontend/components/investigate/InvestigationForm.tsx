"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import {
  createInvestigation,
  mockInvestigation,
  storeInput,
  storeInvestigation,
  type InvestigationInputType,
} from "@/lib/api";

type Mode = "link" | "text" | "image";

const preset =
  "This photograph shows today's massive earthquake in Vizag! Share this so everyone knows!";

function toInputType(mode: Mode): InvestigationInputType {
  return mode === "link" ? "url" : mode;
}

export default function InvestigationForm() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("text");
  const [value, setValue] = useState(preset);
  const [caption, setCaption] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(false);

  async function start() {
    setError(false);
    setSubmitting(true);
    const input = {
      type: toInputType(mode),
      content: value.trim(),
      text: mode === "image" ? caption.trim() || undefined : undefined,
    };
    storeInput(input);
    try {
      const investigation = await createInvestigation(input);
      storeInvestigation(investigation);
      router.push("/investigate/review");
    } catch {
      setSubmitting(false);
      setError(true);
    }
  }

  function continueWithDemo() {
    storeInvestigation(mockInvestigation);
    router.push("/investigate/review");
  }

  return (
    <div>
      <div className="flex flex-wrap gap-2">
        {(
          [
            ["text", "📝 Paste text"],
            ["link", "🔗 Paste a link"],
            ["image", "🖼️ Image / screenshot"],
          ] as [Mode, string][]
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setMode(key)}
            className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors ${
              mode === key
                ? "bg-stone-900 text-white"
                : "border border-stone-300 bg-white text-stone-700 hover:border-stone-400"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="mt-4 rounded-2xl border border-stone-200 bg-white shadow-sm">
        {mode === "text" ? (
          <textarea
            value={value}
            onChange={(e) => setValue(e.target.value)}
            rows={6}
            placeholder="Paste the message, claim or caption you came across…"
            className="w-full resize-none rounded-2xl bg-transparent p-5 text-sm leading-relaxed text-stone-800 outline-none placeholder:text-stone-400"
          />
        ) : null}

        {mode === "link" ? (
          <div className="p-5">
            <input
              type="url"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              placeholder="https://www.instagram.com/p/…"
              className="w-full rounded-xl border border-stone-300 px-4 py-3 text-sm text-stone-800 outline-none placeholder:text-stone-400 focus:border-orange-500"
            />
            <p className="mt-3 text-xs text-stone-500">
              Tip: links are often stripped of context. SourceTrail checks the
              claim behind them.
            </p>
          </div>
        ) : null}

        {mode === "image" ? (
          <div className="space-y-4 p-5">
            <div>
              <label
                htmlFor="image-url"
                className="text-xs font-semibold uppercase tracking-widest text-stone-400"
              >
                Image URL
              </label>
              <input
                id="image-url"
                type="url"
                value={value}
                onChange={(e) => setValue(e.target.value)}
                placeholder="https://…/photo.jpg"
                className="mt-1.5 w-full rounded-xl border border-stone-300 px-4 py-3 text-sm text-stone-800 outline-none placeholder:text-stone-400 focus:border-orange-500"
              />
              <p className="mt-2 text-xs text-stone-500">
                Paste a hosted image URL. Local uploads are coming soon.
              </p>
            </div>
            <div>
              <label
                htmlFor="image-caption"
                className="text-xs font-semibold uppercase tracking-widest text-stone-400"
              >
                Caption / claim you saw (optional)
              </label>
              <textarea
                id="image-caption"
                value={caption}
                onChange={(e) => setCaption(e.target.value)}
                rows={3}
                placeholder="e.g. This photo shows the rescue dog after the earthquake!"
                className="mt-1.5 w-full resize-none rounded-xl border border-stone-300 px-4 py-3 text-sm leading-relaxed text-stone-800 outline-none placeholder:text-stone-400 focus:border-orange-500"
              />
              <p className="mt-2 text-xs text-stone-500">
                The caption becomes the claim SourceTrail investigates against
                the image&apos;s real origin.
              </p>
            </div>
          </div>
        ) : null}
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs text-stone-500">
          Sends your input to the local SourceTrail API
          (<code className="font-mono">localhost:8000</code>). No data leaves
          your machine.
        </p>
        <button
          type="button"
          onClick={start}
          disabled={submitting || !value.trim()}
          className="inline-flex h-11 items-center justify-center gap-2 rounded-full bg-orange-600 px-6 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-orange-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? "Investigating…" : "Start Investigation"}
          {!submitting ? <span aria-hidden="true">→</span> : null}
        </button>
      </div>

      {error ? (
        <div className="mt-4 rounded-2xl border border-amber-300 bg-amber-50 p-4">
          <p className="text-sm font-semibold text-amber-900">
            Could not reach the SourceTrail API.
          </p>
          <p className="mt-1 text-sm text-amber-800">
            Make sure the backend is running on{" "}
            <code className="font-mono">localhost:8000</code>, or continue with
            the bundled demo investigation.
          </p>
          <button
            type="button"
            onClick={continueWithDemo}
            className="mt-3 inline-flex h-10 items-center justify-center gap-2 rounded-full bg-amber-900 px-5 text-sm font-semibold text-amber-50 transition-colors hover:bg-amber-950"
          >
            Continue with demo data
          </button>
        </div>
      ) : null}
    </div>
  );
}
