import type { Investigation } from "@/lib/types";

function Segments({ unit, filled }: { unit: number; filled: number }) {
  return (
    <div className="flex gap-1" aria-hidden="true">
      {Array.from({ length: unit }).map((_, i) => (
        <span
          key={i}
          className={`h-1.5 flex-1 rounded-full ${
            i < filled ? "bg-accent" : "bg-line"
          }`}
        />
      ))}
    </div>
  );
}

interface FactRow {
  label: string;
  unit: number;
  filled: number;
  text: string;
  tone: "accent" | "warning" | "neutral";
}

/**
 * What the trail structurally shows — same media, independent coverage and
 * reposts — derived only from the investigation contract. The bars visualize
 * the real counts; they are not a truth score (SourceTrail never issues one).
 */
export default function TrailFacts({ investigation }: { investigation: Investigation }) {
  const { contextStatus, trail, sourceIndependence } = investigation;
  const reposts = trail.filter(
    (n) => n.kind === "social" || n.kind === "viral",
  ).length;
  const groups = sourceIndependence.groups.length;
  const sameMedia = contextStatus === "COMPARED";

  const rows: FactRow[] = [
    {
      label: "Same media",
      unit: 1,
      filled: sameMedia ? 1 : 0,
      text: sameMedia
        ? "Verified — matched to an earliest version"
        : "Not verified as the same media",
      tone: sameMedia ? "accent" : "warning",
    },
    {
      label: "Independent coverage",
      unit: Math.max(groups, 1),
      filled: Math.max(groups, 1),
      text: `${groups} independent evidence group${groups === 1 ? "" : "s"}`,
      tone: groups > 0 ? "accent" : "neutral",
    },
    {
      label: "Reposts",
      unit: Math.max(Math.min(reposts, 5), 1),
      filled: Math.max(Math.min(reposts, 5), 1),
      text: `${reposts} repost${reposts === 1 ? "" : "s"} in the chain`,
      tone: "neutral",
    },
  ];

  return (
    <div>
      <ul className="space-y-4">
        {rows.map((row) => (
          <li key={row.label}>
            <div className="flex items-baseline justify-between gap-3">
              <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
                {row.label}
              </p>
              <p
                className={`text-xs font-semibold ${
                  row.tone === "warning"
                    ? "text-warning"
                    : row.tone === "accent"
                      ? "text-accent"
                      : "text-muted"
                }`}
              >
                {row.text}
              </p>
            </div>
            <div className="mt-1.5">
              <Segments unit={row.unit} filled={row.filled} />
            </div>
          </li>
        ))}
      </ul>
      <p className="mt-5 text-xs leading-relaxed text-muted">
        This panel describes the trail&apos;s structure — it is not a truth
        score, and SourceTrail never issues one.
      </p>
    </div>
  );
}
