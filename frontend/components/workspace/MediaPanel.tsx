"use client";

import { absoluteUrl, type InvestigationInput } from "@/lib/api";

/**
 * The user's submission rendered back — the screenshot/image they dropped, or
 * the link/claim they pasted. Anchors the workspace so the investigation is
 * always visibly about *their* media.
 */
export default function MediaPanel({
  input,
}: {
  input: InvestigationInput | null;
}) {
  if (input && (input.type === "screenshot" || input.type === "image")) {
    return (
      <div>
        <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
          Your media
        </p>
        {input.content ? (
          <div className="mt-3 overflow-hidden rounded-2xl border border-line bg-background">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={absoluteUrl(input.content)}
              alt="The image or screenshot you submitted"
              className="max-h-80 w-full bg-background object-contain"
            />
          </div>
        ) : (
          <div className="mt-3 rounded-2xl border border-dashed border-line bg-surface p-6 text-center">
            <p className="text-sm text-muted">Media preview</p>
          </div>
        )}
        {input.text ? (
          <p className="mt-3 rounded-xl bg-surface px-4 py-3 text-sm italic leading-relaxed text-muted">
            “{input.text}”
          </p>
        ) : null}
      </div>
    );
  }

  if (input && input.type === "url") {
    return (
      <div>
        <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
          Your link
        </p>
        <div className="mt-3 rounded-2xl border border-line bg-surface p-5">
          <p className="break-all font-mono text-xs leading-relaxed text-accent">
            {input.content}
          </p>
        </div>
      </div>
    );
  }

  if (input && input.type === "text") {
    return (
      <div>
        <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
          Your claim
        </p>
        <div className="mt-3 rounded-2xl border border-line bg-surface p-5">
          <p className="text-sm italic leading-relaxed text-foreground">
            “{input.content}”
          </p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
        Your media
      </p>
      <div className="mt-3 rounded-2xl border border-dashed border-line bg-surface p-6 text-center">
        <p className="text-sm text-muted">
          The image or claim you submitted will appear here.
        </p>
      </div>
    </div>
  );
}
