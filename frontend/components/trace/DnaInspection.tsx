import type { DnaDimension, EvidenceLevel } from "@/lib/types";

const LEVEL_META: Record<
  EvidenceLevel,
  { label: string; chip: string; dot: string }
> = {
  OBSERVED: {
    label: "Observed",
    chip: "border-accent/40 bg-accent/10 text-accent",
    dot: "bg-accent",
  },
  DERIVED: {
    label: "Derived",
    chip: "border-info/40 bg-info/10 text-info",
    dot: "bg-info",
  },
  REPORTED: {
    label: "Reported",
    chip: "border-line bg-surface-2 text-muted",
    dot: "bg-muted",
  },
  INFERRED: {
    label: "Inferred",
    chip: "border-warning/40 bg-warning/10 text-warning",
    dot: "bg-warning",
  },
  UNKNOWN: {
    label: "Unknown",
    chip: "border-line bg-surface-2 text-muted",
    dot: "bg-muted",
  },
};

function alignmentColor(alignment: number | undefined): string {
  if (alignment === undefined || alignment === null) return "bg-muted/50";
  if (alignment >= 0.8) return "bg-accent";
  if (alignment >= 0.5) return "bg-info";
  if (alignment >= 0.25) return "bg-warning";
  return "bg-danger";
}

function alignmentLabel(alignment: number | undefined): string {
  if (alignment === undefined || alignment === null) return "unknown";
  if (alignment >= 0.8) return "strong alignment";
  if (alignment >= 0.5) return "partial alignment";
  if (alignment >= 0.25) return "limited alignment";
  return "major mismatch";
}

/**
 * Evidence DNA — the per-dimension contextual alignment of one evidence
 * object, with the reason for every number. Alignment measures how the media
 * and the claim agree on that dimension; it is never a truth score.
 */
export default function DnaInspection({
  dimensions,
}: {
  dimensions: DnaDimension[];
}) {
  if (dimensions.length === 0) return null;

  return (
    <div className="mt-4 border-t border-line pt-3">
      <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
        Evidence DNA
      </p>
      <ul className="mt-3 space-y-4">
        {dimensions.map((dimension) => {
          const level = LEVEL_META[dimension.level] ?? LEVEL_META.UNKNOWN;
          const width =
            dimension.alignment === undefined || dimension.alignment === null
              ? 0
              : Math.round(dimension.alignment * 100);
          return (
            <li key={dimension.key}>
              <div className="flex items-center justify-between gap-2">
                <p className="text-xs font-semibold text-foreground">
                  {dimension.label}
                </p>
                <span
                  className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest ${level.chip}`}
                >
                  <span
                    className={`h-1 w-1 rounded-full ${level.dot}`}
                    aria-hidden="true"
                  />
                  {level.label}
                </span>
              </div>

              <div className="mt-1.5 flex items-center gap-2">
                <div
                  className="h-1.5 flex-1 overflow-hidden rounded-full bg-line"
                  role="img"
                  aria-label={`${dimension.label}: ${alignmentLabel(
                    dimension.alignment,
                  )}`}
                >
                  <div
                    className={`h-full rounded-full ${alignmentColor(
                      dimension.alignment,
                    )}`}
                    style={{ width: `${width}%` }}
                  />
                </div>
                <span className="w-16 shrink-0 text-right text-[10px] font-bold uppercase tracking-widest text-muted">
                  {alignmentLabel(dimension.alignment)}
                </span>
              </div>

              <p className="mt-1.5 text-xs leading-relaxed text-muted">
                {dimension.observation}
              </p>

              {dimension.comparison ? (
                <p className="mt-1 text-[11px] italic leading-relaxed text-muted/80">
                  {dimension.comparison}
                </p>
              ) : null}

              {dimension.uncertainty ? (
                <p className="mt-1 text-[11px] leading-relaxed text-warning/90">
                  {dimension.uncertainty}
                </p>
              ) : null}

              {dimension.evidence.length > 0 ? (
                <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[11px] leading-relaxed text-muted">
                  {dimension.evidence.map((item, j) => (
                    <li key={j}>{item}</li>
                  ))}
                </ul>
              ) : null}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
