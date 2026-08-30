import type { ContextPoint, Investigation } from "@/lib/types";

const DIMENSION_LABELS: Record<string, string> = {
  date: "Date",
  location: "Location",
  caption: "Caption",
  event: "Event",
  narrative_context: "Narrative",
};

export function dimensionLabel(dimension: string): string {
  const key = dimension.toLowerCase();
  return (
    DIMENSION_LABELS[key] ??
    dimension.charAt(0).toUpperCase() + dimension.slice(1)
  );
}

export function isChanged(type: string): boolean {
  return type !== "same";
}

export type DriftType =
  | "same"
  | "changed"
  | "reframing"
  | "missing"
  | "added"
  | "conflicting"
  | "unknown";

/**
 * Semantic labels for every drift state. "changed" is the broad umbrella the
 * engine has always used; the rest name the specific drift. Colors are
 * semantic, never "green = true / red = fake".
 */
type DriftMeta = {
  label: string;
  dot: string;
  chip: string;
  row: string;
};

export const DRIFT_META: Record<DriftType, DriftMeta> = {
  same: {
    label: "same",
    dot: "bg-accent",
    chip: "border-accent/40 bg-accent/10 text-accent",
    row: "border-transparent",
  },
  changed: {
    label: "changed",
    dot: "bg-warning",
    chip: "border-warning/40 bg-warning/10 text-warning",
    row: "border-warning/20",
  },
  reframing: {
    label: "reframed",
    dot: "bg-warning",
    chip: "border-warning/40 bg-warning/10 text-warning",
    row: "border-warning/20",
  },
  missing: {
    label: "missing",
    dot: "bg-muted",
    chip: "border-line bg-surface-2 text-muted",
    row: "border-transparent",
  },
  added: {
    label: "added",
    dot: "bg-info",
    chip: "border-info/40 bg-info/10 text-info",
    row: "border-info/20",
  },
  conflicting: {
    label: "conflicting",
    dot: "bg-danger",
    chip: "border-danger/40 bg-danger/10 text-danger",
    row: "border-danger/20",
  },
  unknown: {
    label: "unknown",
    dot: "bg-muted",
    chip: "border-dashed border-line bg-surface-2 text-muted",
    row: "border-transparent",
  },
};

export function driftMeta(type: string): DriftMeta {
  return DRIFT_META[type as DriftType] ?? DRIFT_META.changed;
}export interface ContextRow {
  dimension: string;
  original: string;
  current: string;
  type: DriftType;
}

/** Rows to render: the real changes, or a same-value fallback when none. */
export function comparisonRows(inv: Investigation): ContextRow[] {
  if (inv.changes.length > 0) {
    return inv.changes.map((c: ContextPoint) => ({
      dimension: c.dimension,
      original: c.original || "—",
      current: c.current || "—",
      type: c.type,
    }));
  }
  const rows: ContextRow[] = [];
  const pair = [
    {
      dimension: "date",
      original: inv.originalSource.date,
      current: inv.currentContext.date,
    },
    {
      dimension: "location",
      original: inv.originalSource.location,
      current: inv.currentContext.location,
    },
    {
      dimension: "caption",
      original: inv.originalSource.caption,
      current: inv.currentContext.caption,
    },
  ];
  for (const p of pair) {
    if (p.original || p.current) {
      rows.push({
        dimension: p.dimension,
        original: p.original || "—",
        current: p.current || "—",
        type: "same",
      });
    }
  }
  return rows;
}

export function ColumnHeader({
  label,
  date,
  source,
  align,
}: {
  label: string;
  date: string;
  source: string;
  align: "left" | "right";
}) {
  return (
    <div className={align === "right" ? "text-right" : ""}>
      <p className="text-[10px] font-bold uppercase tracking-widest text-accent">
        {label}
      </p>
      <p className="mt-1 text-sm font-semibold text-foreground">{date}</p>
      {source ? <p className="text-xs text-muted">{source}</p> : null}
    </div>
  );
}

export function ChangeTag({
  type,
  dimension,
  tone = "default",
}: {
  type: string;
  dimension: string;
  tone?: "default" | "card";
}) {
  const meta = driftMeta(type);
  const changed = isChanged(type);
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[10px] font-bold uppercase tracking-widest ${
        tone === "card"
          ? meta.chip
          : changed
            ? "border-accent/40 bg-accent/10 text-accent"
            : "border-line bg-surface-2 text-muted"
      }`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${meta.dot}`} aria-hidden="true" />
      {dimensionLabel(dimension)} {meta.label}
    </span>
  );
}
