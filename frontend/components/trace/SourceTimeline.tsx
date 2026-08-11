import type { TrailNode } from "@/lib/types";

const kindStyles: Record<TrailNode["kind"], { dot: string; label: string }> = {
  origin: { dot: "bg-emerald-500", label: "text-emerald-700" },
  article: { dot: "bg-sky-500", label: "text-sky-700" },
  social: { dot: "bg-violet-500", label: "text-violet-700" },
  viral: { dot: "bg-orange-500", label: "text-orange-700" },
};

const kindLabel: Record<TrailNode["kind"], string> = {
  origin: "Original",
  article: "First publication",
  social: "Repost",
  viral: "You saw this",
};

export default function SourceTimeline({ trail }: { trail: TrailNode[] }) {
  return (
    <ol className="relative ml-3 border-l-2 border-dashed border-stone-200">
      {trail.map((node, i) => {
        const s = kindStyles[node.kind];
        return (
          <li key={node.label} className="relative pb-8 pl-8 last:pb-0">
            <span
              className={`absolute -left-[9px] top-1 flex h-4 w-4 items-center justify-center rounded-full ring-4 ring-white ${s.dot}`}
            >
              {i === 0 ? (
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="3"
                  className="h-2 w-2 text-white"
                >
                  <path d="M20 6 9 17l-5-5" />
                </svg>
              ) : null}
            </span>
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`text-[10px] font-bold uppercase tracking-widest ${s.label}`}
              >
                {kindLabel[node.kind]}
              </span>
              {i === 0 ? (
                <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 ring-1 ring-emerald-200">
                  earliest found
                </span>
              ) : null}
              {i === trail.length - 1 ? (
                <span className="rounded-full bg-orange-50 px-2 py-0.5 text-[10px] font-semibold text-orange-700 ring-1 ring-orange-200">
                  viral claim
                </span>
              ) : null}
            </div>
            <p className="mt-1 font-semibold text-stone-900">{node.label}</p>
            {node.detail ? (
              <p className="text-sm text-stone-500">{node.detail}</p>
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}
