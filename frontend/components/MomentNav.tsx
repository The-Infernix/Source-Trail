"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "motion/react";
import { useEffect, useState } from "react";

interface Moment {
  key: string;
  label: string;
  href: string;
  /** Whether this moment is "before" the current one (visualized as done). */
  order: number;
}

const MOMENTS: Moment[] = [
  { key: "drop", label: "Drop", href: "/investigate", order: 1 },
  {
    key: "investigate",
    label: "Investigate",
    href: "/investigate/workspace",
    order: 2,
  },
  {
    key: "question",
    label: "Question",
    href: "/investigate/workspace#question",
    order: 3,
  },
  {
    key: "decide",
    label: "Decide",
    href: "/investigate/workspace#decide",
    order: 4,
  },
];

function useHash(): string {
  const [hash, setHash] = useState("");
  useEffect(() => {
    const sync = () => setHash(window.location.hash);
    sync();
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  return hash;
}

function activeKey(pathname: string, hash: string): string {
  if (pathname === "/investigate") return "drop";
  if (pathname === "/investigate/workspace") {
    // Legacy anchors (#understand / #your-part) map onto the renamed sections.
    if (hash === "#your-part" || hash === "#decide") return "decide";
    if (hash === "#understand" || hash === "#question") return "question";
    return "investigate";
  }
  if (pathname === "/investigate/result") return "question";
  if (pathname === "/investigate/your-part") return "decide";
  return "investigate";
}

/**
 * The four-moment flow (Drop → Investigate → Question → Decide), replacing
 * the old 10-step wizard. The investigation itself — Trace, Compare, Connect
 * — lives inside the workspace as one screen.
 */
export default function MomentNav() {
  const pathname = usePathname();
  const hash = useHash();
  const active = activeKey(pathname, hash);
  const activeOrder = MOMENTS.find((m) => m.key === active)?.order ?? 2;

  if (!pathname.startsWith("/investigate")) return null;

  return (
    <nav aria-label="Investigation flow" className="hidden items-center gap-1 sm:flex">
      {MOMENTS.map((moment, i) => {
        const isCurrent = moment.key === active;
        const isDone = moment.order < activeOrder;
        const direction =
          moment.order > activeOrder
            ? ["nav-forward"]
            : moment.order < activeOrder
              ? ["nav-back"]
              : undefined;
        return (
          <div key={moment.key} className="flex items-center">
            {i > 0 ? (
              <span
                className={`mx-1 h-px w-4 ${
                  isDone || isCurrent ? "bg-accent" : "bg-line"
                }`}
                aria-hidden="true"
              />
            ) : null}
            <Link
              href={moment.href}
              transitionTypes={direction}
              aria-current={isCurrent ? "step" : undefined}
              className={`relative flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[11px] font-semibold transition-colors ${
                isCurrent
                  ? "text-background"
                  : isDone
                    ? "text-accent hover:bg-accent/10"
                    : "text-muted hover:bg-surface hover:text-foreground"
              }`}
            >
              {isCurrent ? (
                <motion.span
                  layoutId="moment-pill"
                  className="absolute inset-0 rounded-full bg-accent"
                  transition={{ type: "spring", stiffness: 420, damping: 30 }}
                />
              ) : null}
              <span className="relative z-10 flex items-center gap-1.5">
                <span
                  className={`flex h-4 w-4 items-center justify-center rounded-full text-[10px] font-bold ${
                    isCurrent
                      ? "bg-background/25"
                      : isDone
                        ? "bg-accent/15"
                        : "bg-line"
                  }`}
                >
                  {isDone ? "✓" : moment.order}
                </span>
                {moment.label}
              </span>
            </Link>
          </div>
        );
      })}
    </nav>
  );
}
