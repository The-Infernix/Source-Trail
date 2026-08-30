"use client";

import type { ClaimComponent } from "@/lib/types";

const STATUS_META: Record<
  ClaimComponent["status"],
  { label: string; className: string }
> = {
  asserted: {
    label: "claimed",
    className: "border-accent/40 bg-accent/10 text-accent",
  },
  implicit: {
    label: "implied",
    className: "border-info/40 bg-info/10 text-info",
  },
  unknown: {
    label: "unstated",
    className: "border-dashed border-line bg-surface-2 text-muted",
  },
};

/**
 * The decomposed claim — one chip per atomic, independently investigable
 * part. `status` says whether the claim asserts that value, implies it, or
 * leaves it unstated. It never says whether the value is true or false.
 */
export default function ClaimComponents({
  components,
  selected,
  onSelect,
}: {
  components: ClaimComponent[];
  selected: string | null;
  onSelect: (id: string | null) => void;
}) {
  return (
    <ul className="flex flex-wrap gap-2" aria-label="The parts of this claim">
      {components.map((comp) => {
        const meta = STATUS_META[comp.status] ?? STATUS_META.unknown;
        const isSelected = comp.id === selected;
        return (
          <li key={comp.id}>
            <button
              type="button"
              onClick={() => onSelect(isSelected ? null : comp.id)}
              aria-pressed={isSelected}
              title={`${comp.label}: ${comp.value} (${meta.label})`}
              className={`group inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${
                meta.className
              } ${isSelected ? "ring-2 ring-accent/60" : ""}`}
            >
              <span className="text-[10px] font-bold uppercase tracking-widest">
                {comp.label}
              </span>
              <span className="max-w-[220px] truncate text-xs font-medium text-foreground/90">
                {comp.value}
              </span>
              {isSelected ? (
                <span
                  aria-hidden="true"
                  className="text-[10px] font-bold uppercase tracking-widest text-accent"
                >
                  ✓
                </span>
              ) : null}
            </button>
          </li>
        );
      })}
    </ul>
  );
}
