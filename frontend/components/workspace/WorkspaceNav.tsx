"use client";

import { motion } from "motion/react";
import { useEffect, useState } from "react";

const SECTIONS = [
  { id: "trace", label: "Trace" },
  { id: "context", label: "Context" },
  { id: "evidence", label: "Evidence" },
  { id: "understand", label: "Understand" },
  { id: "your-part", label: "Your Part" },
];

/**
 * The in-workspace jump nav. The investigation is one screen; this lets the
 * user move between its sections without any Next/Back wizardry. The active
 * underline slides between items and a progress line fills as you scroll.
 */
export default function WorkspaceNav() {
  const [active, setActive] = useState("trace");
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const sections = SECTIONS.map((s) =>
      document.getElementById(s.id),
    ).filter((el): el is HTMLElement => el !== null);

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) setActive(entry.target.id);
        }
      },
      { rootMargin: "-30% 0px -60% 0px", threshold: 0 },
    );
    sections.forEach((section) => observer.observe(section));

    const onScroll = () => {
      const first = sections[0];
      const last = sections[sections.length - 1];
      if (!first || !last) return;
      const start = first.offsetTop - 120;
      const end = last.offsetTop + last.offsetHeight - 200;
      const p = Math.min(1, Math.max(0, (window.scrollY - start) / (end - start)));
      setProgress(p);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", onScroll);
    };
  }, []);

  return (
    <nav className="sticky top-16 z-10 border-b border-line bg-background/85 backdrop-blur">
      <div className="mx-auto flex w-full max-w-5xl gap-1 overflow-x-auto px-4 sm:px-6">
        {SECTIONS.map((section) => {
          const isActive = active === section.id;
          return (
            <a
              key={section.id}
              href={`#${section.id}`}
              aria-current={isActive ? "location" : undefined}
              className={`relative shrink-0 px-3 py-3 text-xs font-semibold uppercase tracking-widest transition-colors ${
                isActive ? "text-accent" : "text-muted hover:text-foreground"
              }`}
            >
              {section.label}
              {isActive ? (
                <motion.span
                  layoutId="workspace-nav-underline"
                  className="absolute inset-x-0 bottom-0 h-0.5 rounded-full bg-accent shadow-[0_0_12px_rgb(180_255_58_/_0.8)]"
                  transition={{ type: "spring", stiffness: 420, damping: 30 }}
                />
              ) : null}
            </a>
          );
        })}
      </div>
      <div
        aria-hidden="true"
        className="absolute bottom-0 left-0 h-px bg-accent/40 transition-[width] duration-150 ease-out"
        style={{ width: `${Math.round(progress * 100)}%` }}
      />
    </nav>
  );
}
