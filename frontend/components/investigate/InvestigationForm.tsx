"use client";

import type { FormEvent } from "react";
import { useState } from "react";
import {
  storeTraceFocus,
  type TraceFocus,
} from "@/lib/api";
import {
  INPUT_MODES,
  TRACE_FOCUS_OPTIONS,
  useInvestigationInput,
} from "@/lib/useInvestigationInput";

export default function InvestigationForm() {
  const {
    mode,
    setMode,
    value,
    setValue,
    caption,
    setCaption,
    uploaded,
    uploading,
    uploadError,
    dragging,
    setDragging,
    submitting,
    isMediaMode,
    fileInputRef,
    handleFiles,
    start,
    clearUpload,
    absoluteUrl,
  } = useInvestigationInput();
  const [focus, setFocus] = useState<TraceFocus>("context");

  function handleStart() {
    storeTraceFocus(focus);
    void start();
  }

  return (
    <form
      onSubmit={(e: FormEvent) => {
        e.preventDefault();
        handleStart();
      }}
    >
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {INPUT_MODES.map((m) => (
          <button
            key={m.key}
            type="button"
            onClick={() => setMode(m.key)}
            className={`flex items-center justify-center gap-2 rounded-2xl border px-4 py-3 text-sm font-semibold transition-colors ${
              mode === m.key
                ? "border-accent bg-accent text-background"
                : "border-line bg-surface text-muted hover:border-white/25 hover:text-foreground"
            }`}
          >
            <span aria-hidden="true">{m.icon}</span>
            {m.label}
          </button>
        ))}
      </div>

      <div className="mt-4 rounded-3xl border border-line bg-surface p-5 sm:p-6">
        {isMediaMode ? (
          uploaded ? (
            <div className="space-y-3">
              <div className="overflow-hidden rounded-2xl border border-line bg-background">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={absoluteUrl(uploaded.url)}
                  alt="Uploaded image preview"
                  className="max-h-72 w-full bg-background object-contain"
                />
              </div>
              <div className="flex items-center justify-between gap-3">
                <p className="truncate text-xs text-muted">
                  {uploaded.filename} ·{" "}
                  {Math.max(1, Math.round(uploaded.size / 1024))} KB
                </p>
                <button
                  type="button"
                  onClick={clearUpload}
                  className="shrink-0 rounded-full border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-foreground transition-colors hover:border-white/25"
                >
                  Remove image
                </button>
              </div>
            </div>
          ) : (
            <div
              onDragOver={(e) => {
                if (uploading) return;
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                if (uploading) return;
                e.preventDefault();
                setDragging(false);
                void handleFiles(e.dataTransfer.files);
              }}
              className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors ${
                dragging
                  ? "border-accent bg-accent/10"
                  : "border-line bg-background/60"
              } ${uploading ? "pointer-events-none opacity-70" : ""}`}
            >
              <span className="text-3xl" aria-hidden="true">
                {mode === "screenshot" ? "📷" : "🖼️"}
              </span>
              <p className="mt-3 text-base font-semibold text-foreground">
                {mode === "screenshot"
                  ? "Drop a screenshot here"
                  : "Drop an image here"}
              </p>
              <p className="mt-1 text-sm text-muted">
                …or{" "}
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploading}
                  className="font-semibold text-accent underline underline-offset-2 hover:text-accent/90"
                >
                  browse your files
                </button>
              </p>
              <p className="mt-3 max-w-sm text-xs leading-relaxed text-muted">
                {INPUT_MODES.find((m) => m.key === mode)?.hint}
              </p>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => void handleFiles(e.target.files)}
              />
              {uploading ? (
                <p className="mt-3 inline-flex items-center gap-2 text-xs text-muted">
                  <span
                    aria-hidden="true"
                    className="h-3 w-3 animate-spin rounded-full border-2 border-accent border-t-transparent"
                  />
                  Uploading…
                </p>
              ) : null}
              {uploadError ? (
                <p className="mt-3 text-xs font-semibold text-danger">
                  {uploadError}
                </p>
              ) : null}
            </div>
          )
        ) : null}

        {mode === "link" ? (
          <div className="p-1">
            <label
              htmlFor="investigate-link"
              className="text-xs font-semibold uppercase tracking-widest text-muted"
            >
              Paste the link
            </label>
            <input
              id="investigate-link"
              type="url"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              placeholder="https://www.instagram.com/p/…"
              className="mt-2 w-full rounded-2xl border border-line bg-background/60 px-4 py-3.5 text-sm text-foreground outline-none placeholder:text-muted focus:border-accent"
            />
            <p className="mt-3 text-xs leading-relaxed text-muted">
              Links are often stripped of context. SourceTrail checks the claim
              behind them.
            </p>
          </div>
        ) : null}

        {mode === "claim" ? (
          <div className="p-1">
            <label
              htmlFor="investigate-claim"
              className="text-xs font-semibold uppercase tracking-widest text-muted"
            >
              Paste the message, claim or caption
            </label>
            <textarea
              id="investigate-claim"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              rows={4}
              placeholder="e.g. This photo shows the damage after the storm!"
              className="mt-2 w-full resize-none rounded-2xl border border-line bg-background/60 px-4 py-3.5 text-sm leading-relaxed text-foreground outline-none placeholder:text-muted focus:border-accent"
            />
          </div>
        ) : null}

        {isMediaMode ? (
          <div className="mt-4 border-t border-line pt-4">
            <label
              htmlFor="investigate-caption"
              className="text-xs font-semibold uppercase tracking-widest text-muted"
            >
              Caption / claim you saw (optional)
            </label>
            <textarea
              id="investigate-caption"
              value={caption}
              onChange={(e) => setCaption(e.target.value)}
              rows={2}
              placeholder="e.g. They're saying this is from today — is it?"
              className="mt-2 w-full resize-none rounded-2xl border border-line bg-background/60 px-4 py-3 text-sm leading-relaxed text-foreground outline-none placeholder:text-muted focus:border-accent"
            />
            <p className="mt-2 text-xs leading-relaxed text-muted">
              Leave it blank and SourceTrail reads the text straight from the
              image.
            </p>
          </div>
        ) : null}
      </div>

      <div className="mt-6 rounded-3xl border border-line bg-surface p-5 sm:p-6">
        <p className="text-xs font-semibold uppercase tracking-widest text-muted">
          What do you want to trace?
        </p>
        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          {TRACE_FOCUS_OPTIONS.map((opt) => (
            <button
              key={opt.key}
              type="button"
              onClick={() => setFocus(opt.key)}
              aria-pressed={focus === opt.key}
              className={`rounded-2xl border p-4 text-left transition-colors ${
                focus === opt.key
                  ? "border-accent bg-accent/10"
                  : "border-line bg-background/60 hover:border-white/25"
              }`}
            >
              <span className="text-xl" aria-hidden="true">
                {opt.key === "origin"
                  ? "🧬"
                  : opt.key === "context"
                    ? "🧩"
                    : "🔎"}
              </span>
              <p className="mt-2 text-sm font-semibold text-foreground">
                {opt.question}
              </p>
              <p className="mt-1 text-xs leading-relaxed text-muted">
                {opt.hint}
              </p>
            </button>
          ))}
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
        <p className="text-xs text-muted">
          Sends your input to the local SourceTrail API (localhost:8000). No
          data leaves your machine.
        </p>
        <button
          type="submit"
          onClick={handleStart}
          disabled={submitting || uploading || !value.trim()}
          className="inline-flex h-12 items-center justify-center gap-2 rounded-full bg-accent px-7 text-sm font-bold text-background shadow-[0_0_24px_rgb(180_255_58_/_0.2)] transition-colors hover:bg-accent/90 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
        >
          Trace it
          <span aria-hidden="true">→</span>
        </button>
      </div>
    </form>
  );
}
