import type { ReactNode } from "react";

import type { Investigation, LineageNode } from "@/lib/types";

function LevelCard({
  eyebrow,
  title,
  children,
}: {
  eyebrow: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <div className="rounded-2xl border border-line bg-surface p-4">
      <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
        {eyebrow}
      </p>
      <p className="mt-0.5 text-sm font-semibold text-foreground">{title}</p>
      <ul className="mt-3 space-y-2">{children}</ul>
    </div>
  );
}

export default function SourceIndependence({
  sourceIndependence,
}: {
  sourceIndependence: Investigation["sourceIndependence"];
}) {
  const { sources, publishers, groups } = sourceIndependence;
  const lineages = sourceIndependence.lineages ?? [];
  const lineageGraph = sourceIndependence.lineageGraph ?? [];

  return (
    <div className="space-y-4">
      {/* Level 1 — every source found */}
      <LevelCard
        eyebrow="Level 1 · Sources found"
        title={`${sources.length} source(s) on the trail`}
      >
        {sources.map((source) => (
          <li
            key={`${source.name}-${source.domain ?? ""}-${source.url ?? ""}`}
            className="flex items-center justify-between gap-2 text-sm"
          >
            <span className="font-medium text-foreground">{source.name}</span>
            <span className="text-xs text-muted">
              {source.role ?? "source"}
            </span>
          </li>
        ))}
      </LevelCard>

      {/* Level 2 — grouped by publisher */}
      <LevelCard
        eyebrow="Level 2 · Publishers"
        title={`${publishers.length} distinct publisher(s)`}
      >
        {publishers.map((publisher) => (
          <li
            key={publisher.publisher}
            className="flex items-center justify-between gap-2 text-sm"
          >
            <span className="flex items-center gap-2 font-medium text-foreground">
              {publisher.publisher}
              {publisher.independent ? (
                <span className="rounded-full bg-accent/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest text-accent">
                  corroborates
                </span>
              ) : (
                <span className="rounded-full bg-line px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest text-muted">
                  not independent
                </span>
              )}
            </span>
            <span className="text-xs text-muted">
              {publisher.sourceCount}{" "}
              {publisher.sourceCount === 1 ? "source" : "sources"}
            </span>
          </li>
        ))}
      </LevelCard>

      {/* Level 3 — independent evidence groups */}
      <LevelCard
        eyebrow="Level 3 · Independent evidence"
        title={`${groups.length} independent evidence group(s)`}
      >
        {groups.length === 0 ? (
          <li className="text-sm text-muted">
            No publisher independently corroborates the findings.
          </li>
        ) : (
          groups.map((group) => (
            <li key={group.publisher} className="text-sm">
              <span className="font-medium text-foreground">
                {group.publisher}
              </span>
              <span className="ml-2 text-xs text-muted">
                {group.evidenceTypes.join(", ")}
              </span>
              {group.note ? (
                <p className="mt-1 text-xs leading-relaxed text-muted">
                  {group.note}
                </p>
              ) : null}
            </li>
          ))
        )}
      </LevelCard>

      {/* Level 4 — reporting lineages */}
      {lineages.length > 0 ? (
        <LevelCard
          eyebrow="Level 4 · Reporting lineages"
          title={`${lineages.length} reporting lineage(s) behind the sources`}
        >
          {lineages.map((lineage) => (
            <li key={lineage.id} className="text-sm">
              <div className="flex items-center justify-between gap-2">
                <span className="font-medium text-foreground">
                  {lineage.root}
                </span>
                {lineage.independent ? (
                  <span className="shrink-0 rounded-full bg-accent/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest text-accent">
                    independent
                  </span>
                ) : (
                  <span className="shrink-0 rounded-full bg-line px-2 py-0.5 text-[10px] font-bold uppercase tracking-widest text-muted">
                    repeats one report
                  </span>
                )}
              </div>
              <p className="mt-0.5 text-xs text-muted">
                {lineage.publisherCount} publisher(s) · {lineage.sourceCount}{" "}
                source(s)
              </p>
              {lineage.note ? (
                <p className="mt-1 text-xs leading-relaxed text-muted">
                  {lineage.note}
                </p>
              ) : null}
              {lineageGraph.length > 0 ? (
                <LineageTree
                  graph={lineageGraph}
                  rootId={lineage.id}
                />
              ) : null}
            </li>
          ))}
        </LevelCard>
      ) : null}

      <p className="rounded-xl bg-surface px-3 py-2 text-xs leading-relaxed text-muted">
        Multiple websites repeating the same source are not multiple
        confirmations — sources ≠ publishers ≠ reporting lineages ≠ independent
        evidence groups.
      </p>
    </div>
  );
}

/**
 * Renders one reporting-lineage tree (origin → publishers → sources) as an
 * indented, fully inspectable hierarchy. Every node's contribution to the
 * lineage is stated, never implied.
 */
function LineageTree({
  graph,
  rootId,
}: {
  graph: LineageNode[];
  rootId: string;
}) {
  const childrenOf = buildChildrenMap(graph);
  const roots = graph.filter((n) => !n.parent_id && n.id.startsWith(rootId));

  if (roots.length === 0) return null;

  return (
    <ul className="mt-2 space-y-1 border-l border-line pl-3">
      {roots.map((root) => (
        <TreeNode key={root.id} node={root} childrenOf={childrenOf} depth={0} />
      ))}
    </ul>
  );
}

function buildChildrenMap(graph: LineageNode[]) {
  return graph.reduce<Map<string, LineageNode[]>>((map, node) => {
    if (node.parent_id) {
      const list = map.get(node.parent_id) ?? [];
      list.push(node);
      map.set(node.parent_id, list);
    }
    return map;
  }, new Map());
}

function TreeNode({
  node,
  childrenOf,
  depth,
}: {
  node: LineageNode;
  childrenOf: Map<string, LineageNode[]>;
  depth: number;
}) {
  const children = childrenOf.get(node.id) ?? [];
  return (
    <li>
      <div className="flex items-center gap-2 py-0.5">
        <span
          className={`text-xs font-medium ${
            node.kind === "origin" ? "text-accent" : "text-foreground"
          }`}
        >
          {node.label}
        </span>
        {node.evidence_contribution ? (
          <span className="text-[11px] italic text-muted">
            {node.evidence_contribution}
          </span>
        ) : null}
        {node.independent ? (
          <span className="rounded-full bg-accent/10 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-widest text-accent">
            independent
          </span>
        ) : null}
      </div>
      {children.length > 0 ? (
        <ul className="ml-3 mt-1 space-y-1 border-l border-line pl-3">
          {children.map((child) => (
            <TreeNode
              key={child.id}
              node={child}
              childrenOf={childrenOf}
              depth={depth + 1}
            />
          ))}
        </ul>
      ) : null}
    </li>
  );
}
