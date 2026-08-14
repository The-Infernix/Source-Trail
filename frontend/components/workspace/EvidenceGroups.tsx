import type { Investigation } from "@/lib/types";

const groups = [
  {
    key: "primary" as const,
    dot: "bg-accent",
    badge: "Primary evidence",
    title: "Original source",
  },
  {
    key: "supporting" as const,
    dot: "bg-info",
    badge: "Independent reporting",
    title: "Supporting evidence",
  },
  {
    key: "conflicting" as const,
    dot: "bg-danger",
    badge: "Conflicting evidence",
    title: "Challenges the current claim",
  },
];

export default function EvidenceGroups({
  investigation,
}: {
  investigation: Investigation;
}) {
  return (
    <div className="space-y-5">
      {groups.map((group) => (
        <div key={group.key} className="rounded-2xl border border-line bg-surface">
          <div className="flex items-center gap-2.5 border-b border-line px-5 py-3.5">
            <span className={`h-2.5 w-2.5 rounded-full ${group.dot}`} />
            <p className="text-xs font-bold uppercase tracking-widest text-muted">
              {group.badge}
            </p>
          </div>
          <ul className="divide-y divide-line">
            {investigation.evidence[group.key].map((item) => (
              <li key={item.title} className="px-5 py-4">
                <p className="font-semibold text-foreground">{item.title}</p>
                <p className="mt-1 text-sm leading-relaxed text-muted">
                  {item.description}
                </p>
                {item.source ? (
                  <p className="mt-2 text-xs font-medium text-muted">
                    Source: {item.source}
                  </p>
                ) : null}
                {item.url ? (
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-1 inline-block text-xs font-semibold text-accent underline underline-offset-2 hover:text-accent/90"
                  >
                    Open source
                  </a>
                ) : null}
              </li>
            ))}
            {investigation.evidence[group.key].length === 0 ? (
              <li className="px-5 py-4 text-sm text-muted">
                No {group.title.toLowerCase()} found.
              </li>
            ) : null}
          </ul>
        </div>
      ))}

      <div className="rounded-2xl border border-line bg-surface-2 p-5">
        <p className="font-semibold text-foreground">Evidence strength</p>
        <p className="mt-2 text-sm leading-relaxed text-muted">
          {investigation.evidence.primary.length} primary,{" "}
          {investigation.evidence.supporting.length} supporting and{" "}
          {investigation.evidence.conflicting.length} conflicting item(s) were
          attached to the changes detected in Context. There is no percentage
          score here, because a claim this nuanced can’t be reduced to a number.
        </p>
      </div>
    </div>
  );
}
