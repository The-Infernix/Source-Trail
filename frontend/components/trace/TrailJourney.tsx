"use client";

import type { CSSProperties } from "react";
import { motion, useReducedMotion } from "motion/react";
import type { Investigation, TrailNode } from "@/lib/types";

const kindMeta: Record<TrailNode["kind"], { label: string; icon: string }> = {
  origin: { label: "Original", icon: "📍" },
  article: { label: "Coverage", icon: "📰" },
  social: { label: "Repost", icon: "🔁" },
  viral: { label: "You saw this", icon: "📲" },
};

function hopLabel(node: TrailNode): string {
  switch (node.kind) {
    case "article":
      return "covered in";
    case "social":
      return "reposted to";
    case "viral":
      return "shared to you";
    default:
      return "earliest appearance";
  }
}

interface NodeMeta {
  primary?: string;
  secondary?: string;
  caption?: string;
}

function metaFor(
  node: TrailNode,
  isFirst: boolean,
  isLast: boolean,
  inv: Investigation,
): NodeMeta {
  if (isFirst) {
    const block = inv.originalSource;
    return {
      primary: [block.date, block.source].filter(Boolean).join(" · ") || undefined,
      secondary: block.location || undefined,
      caption: block.caption || undefined,
    };
  }
  if (isLast) {
    const block = inv.currentContext;
    return {
      primary: [block.date, block.source].filter(Boolean).join(" · ") || undefined,
      secondary: block.location || undefined,
      caption: block.caption || undefined,
    };
  }
  return { primary: node.detail || undefined };
}

export default function TrailJourney({ investigation }: { investigation: Investigation }) {
  const { trail, contextStatus } = investigation;
  const prefersReduced = useReducedMotion();

  if (trail.length === 0) {
    return (
      <div className="rounded-2xl border border-line bg-surface p-6 text-center">
        <p className="text-sm font-semibold text-foreground">
          No trail could be built
        </p>
        <p className="mx-auto mt-1 max-w-sm text-sm text-muted">
          SourceTrail found no sources that could be connected into a
          provenance chain for this input.
        </p>
      </div>
    );
  }

  return (
    <ol>
      {trail.map((node, i) => {
        const isFirst = i === 0;
        const isLast = i === trail.length - 1;
        const meta = metaFor(node, isFirst, isLast, investigation);
        const isVerifiedOrigin = isFirst && contextStatus === "COMPARED";

        return (
          <motion.li
            key={`${node.kind}-${i}-${node.label}`}
            initial={
              prefersReduced
                ? { opacity: 1 }
                : { opacity: 0, y: 20, filter: "blur(4px)" }
            }
            whileInView={
              prefersReduced
                ? { opacity: 1 }
                : { opacity: 1, y: 0, filter: "blur(0px)" }
            }
            viewport={{ once: true, margin: "-8% 0px -8% 0px" }}
            transition={{
              duration: 0.5,
              ease: [0.16, 1, 0.3, 1],
              delay: i * 0.12,
            }}
            className="flex gap-4"
          >
            <div className="flex w-10 shrink-0 flex-col items-center">
              <span
                className={`flex h-10 w-10 items-center justify-center rounded-2xl border text-base ${
                  isFirst
                    ? "border-accent/40 bg-accent/10"
                    : isLast
                      ? "border-warning/30 bg-warning/10"
                      : "border-line bg-surface"
                }`}
                aria-hidden="true"
              >
                {kindMeta[node.kind].icon}
              </span>
              {!isLast ? (
                <span
                  className="relative mt-1 w-px flex-1 overflow-hidden border-l-2 border-dashed border-line"
                  aria-hidden="true"
                >
                  <span
                    className="absolute left-1/2 top-0 h-1.5 w-1.5 -translate-x-1/2 rounded-full bg-accent shadow-[0_0_10px_rgb(180_255_58_/_0.9)]"
                    style={{
                      animation: `trail-pulse ${2 + i * 0.4}s ease-in-out ${i * 0.3}s infinite`,
                      "--pulse-distance": "200px",
                    } as CSSProperties}
                  />
                </span>
              ) : null}
            </div>

            <div className={`min-w-0 flex-1 ${isLast ? "pb-0" : "pb-6"}`}>
              <div
                className={`rounded-3xl border p-5 ${
                  isFirst
                    ? "border-accent/30 bg-accent/5"
                    : isLast
                      ? "border-warning/30 bg-warning/5"
                      : "border-line bg-surface"
                }`}
              >
                <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
                  {i === 0 ? "earliest appearance" : `↳ ${hopLabel(node)}`}
                </p>
                <div className="mt-1 flex flex-wrap items-center gap-2">
                  <span className="text-[10px] font-bold uppercase tracking-widest text-muted">
                    {kindMeta[node.kind].label}
                  </span>
                  {isFirst ? (
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest ${
                        isVerifiedOrigin
                          ? "bg-accent/10 text-accent"
                          : "bg-warning/10 text-warning"
                      }`}
                    >
                      {isVerifiedOrigin ? "earliest found" : "discovery only"}
                    </span>
                  ) : null}
                  {isLast ? (
                    <span className="rounded-full bg-warning/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest text-warning">
                      the post you saw
                    </span>
                  ) : null}
                </div>
                <p className="mt-1.5 font-semibold text-foreground">
                  {node.label}
                </p>
                {meta.primary ? (
                  <p className="mt-1 text-sm text-muted">{meta.primary}</p>
                ) : null}
                {meta.secondary ? (
                  <p className="text-sm text-muted">{meta.secondary}</p>
                ) : null}
                {meta.caption ? (
                  <p className="mt-2 rounded-xl bg-background/60 px-3 py-2 text-sm italic leading-relaxed text-muted">
                    “{meta.caption}”
                  </p>
                ) : null}
              </div>
            </div>
          </motion.li>
        );
      })}
    </ol>
  );
}
