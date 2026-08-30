"use client";

import { useMemo, useState } from "react";
import type { GraphEdge, GraphNode, Investigation } from "@/lib/types";
import { palette } from "@/lib/palette";
import DnaInspection from "./DnaInspection";

const NODE_W = 168;
const NODE_H = 64;
const COL_GAP = 220;
const LANE_Y = 28;
const EVENT_Y = 148;
const PAD_X = 20;
const HEIGHT = 224;

const KIND_META: Record<string, { label: string; icon: string }> = {
  origin: { label: "Original", icon: "📍" },
  article: { label: "Coverage", icon: "📰" },
  factcheck: { label: "Fact check", icon: "🔍" },
  social: { label: "Repost", icon: "🔁" },
  viral: { label: "You saw this", icon: "📲" },
  event: { label: "Claim · event", icon: "🧩" },
  source: { label: "Source", icon: "📄" },
};

const EDGE_COLOR: Record<string, string> = {
  SAME_MEDIA: palette.accent,
  ORIGINAL_MEDIA: palette.accent,
  REPOST_OF: palette.info,
  SYNDICATED_FROM: palette.info,
  DERIVED_FROM: palette.info,
  REPORTS_ON: palette.info,
  CLAIMS: palette.warning,
  CONTRADICTS: palette.danger,
  REFERENCES: palette.muted,
};

function edgeColor(relationship: string): string {
  return EDGE_COLOR[relationship] ?? palette.muted;
}

const MARKER_NAME: Record<string, string> = {
  SAME_MEDIA: "accent",
  ORIGINAL_MEDIA: "accent",
  REPOST_OF: "info",
  SYNDICATED_FROM: "info",
  DERIVED_FROM: "info",
  REPORTS_ON: "info",
  CLAIMS: "warning",
  CONTRADICTS: "danger",
  REFERENCES: "muted",
};

function markerName(relationship: string): string {
  return MARKER_NAME[relationship] ?? "muted";
}

const LEGEND: { rel: string; label: string }[] = [
  { rel: "SAME_MEDIA", label: "Same media" },
  { rel: "REPOST_OF", label: "Repost · coverage" },
  { rel: "CLAIMS", label: "Claims" },
  { rel: "CONTRADICTS", label: "Contradicts" },
  { rel: "REFERENCES", label: "References" },
];

function kindMeta(kind: string): { label: string; icon: string } {
  return KIND_META[kind] ?? { label: "Source", icon: "📄" };
}

interface PositionedNode extends GraphNode {
  x: number;
  y: number;
}

function layout(nodes: GraphNode[]): PositionedNode[] {
  const current = nodes.filter((n) => n.current);
  const rest = nodes.filter((n) => !n.current);
  rest.sort(
    (a, b) =>
      (a.published ?? "9999").localeCompare(b.published ?? "9999") ||
      a.label.localeCompare(b.label),
  );
  const ordered = [...rest, ...current];
  return ordered.map((node, i) => ({
    ...node,
    x: PAD_X + i * COL_GAP,
    y: node.kind === "event" ? EVENT_Y : LANE_Y,
  }));
}

function edgeGeometry(
  from: PositionedNode,
  to: PositionedNode,
): { d: string; mx: number; my: number } {
  const sx = from.x + NODE_W / 2;
  const sy = from.y + NODE_H / 2;
  const tx = to.x + NODE_W / 2;
  const ty = to.y + NODE_H / 2;
  const dx = tx - sx;
  const dy = ty - sy;
  const len = Math.hypot(dx, dy) || 1;
  const nx = dx / len;
  const ny = dy / len;
  const startX = sx + nx * (NODE_W / 2);
  const startY = sy + ny * (NODE_H / 2);
  const endX = tx - nx * (NODE_W / 2);
  const endY = ty - ny * (NODE_H / 2);

  const midX = (startX + endX) / 2;
  const midY = (startY + endY) / 2;
  let cx1: number;
  let cy1: number;
  let cx2: number;
  let cy2: number;

  if (Math.abs(dy) < 1) {
    const bow = 26;
    const up = sy <= LANE_Y + 4 ? -bow : bow;
    cx1 = midX;
    cy1 = startY + up;
    cx2 = midX;
    cy2 = endY + up;
  } else {
    cx1 = startX;
    cy1 = midY;
    cx2 = endX;
    cy2 = midY;
  }
  const d = `M ${startX} ${startY} C ${cx1} ${cy1}, ${cx2} ${cy2}, ${endX} ${endY}`;
  const t = 0.5;
  const bx =
    (1 - t) * (1 - t) * startX +
    2 * (1 - t) * t * cx1 +
    t * t * cx2;
  const by =
    (1 - t) * (1 - t) * startY +
    2 * (1 - t) * t * cy1 +
    t * t * cy2;
  return { d, mx: bx, my: by };
}

/**
 * The interactive evidence graph. Nodes are real provenance stops (and the
 * claim event); edges are the evidence-backed relationships between them.
 * Clicking a node opens its evidence panel. This is a graph of *what was
 * found and how things are connected* — never a truth verdict.
 */
export default function EvidenceGraph({
  investigation,
}: {
  investigation: Investigation;
}) {
  const graph = investigation.graph;
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [hoverEdge, setHoverEdge] = useState<string | null>(null);

  const positioned = useMemo(
    () => (graph ? layout(graph.nodes) : []),
    [graph],
  );

  if (!graph || positioned.length === 0) {
    return (
      <div className="rounded-3xl border border-line bg-surface p-6 text-center">
        <p className="text-sm font-semibold text-foreground">
          No graph could be built
        </p>
        <p className="mx-auto mt-1 max-w-sm text-sm text-muted">
          The sources found could not be connected into a provenance graph for
          this input.
        </p>
      </div>
    );
  }

  const nodeById = new Map(positioned.map((n) => [n.id, n]));
  const width = PAD_X * 2 + (positioned.length - 1) * COL_GAP + NODE_W;
  const selected = selectedId ? (nodeById.get(selectedId) ?? null) : null;
  const incidentEdges = selected
    ? graph.edges.filter(
        (e) => e.from_id === selected.id || e.to_id === selected.id,
      )
    : [];
  const selectedDna = selected
    ? (investigation.intelligence?.dna ?? []).find(
        (d) => d.node_id === selected.id,
      )
    : null;

  interface PlacedEdge {
    edge: GraphEdge;
    d: string;
    mx: number;
    my: number;
  }

  // Geometry for every drawable edge, with labels staggered when two edges
  // share (nearly) the same midpoint so overlapping labels stay readable.
  const placedEdges: PlacedEdge[] = graph.edges.flatMap((edge) => {
    const from = nodeById.get(edge.from_id);
    const to = nodeById.get(edge.to_id);
    if (!from || !to) return [];
    const { d, mx, my } = edgeGeometry(from, to);
    return [{ edge, d, mx, my }];
  });
  const labelBuckets = new Map<string, PlacedEdge[]>();
  for (const placed of placedEdges) {
    const key = `${Math.round(placed.mx / 4)}:${Math.round(placed.my / 4)}`;
    const bucket = labelBuckets.get(key);
    if (bucket) bucket.push(placed);
    else labelBuckets.set(key, [placed]);
  }
  for (const bucket of labelBuckets.values()) {
    if (bucket.length < 2) continue;
    const spread = (bucket.length - 1) * 14;
    bucket.forEach((placed, i) => {
      placed.my = placed.my - spread / 2 + i * 14;
    });
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_300px]">
      <div className="overflow-hidden rounded-3xl border border-line bg-surface">
        <div className="border-b border-line bg-surface-2 px-5 py-4">
          <p className="text-sm font-semibold text-foreground">
            The evidence graph
          </p>
          <p className="mt-0.5 text-xs text-muted">
            Every connection carries the observation that justifies it. Select
            a node to open its evidence.
          </p>
        </div>
        <div className="overflow-x-auto">
          <div
            className="relative"
            style={{ width, height: HEIGHT, minWidth: width }}
          >
            <svg
              className="absolute inset-0"
              width={width}
              height={HEIGHT}
              role="img"
              aria-label="Evidence graph showing how the sources are connected"
            >
              <defs>
                {[
                  "accent",
                  "info",
                  "warning",
                  "danger",
                  "muted",
                ].map((name) => (
                  <marker
                    key={name}
                    id={`st-edge-${name}`}
                    viewBox="0 0 8 8"
                    refX="7"
                    refY="4"
                    markerWidth="7"
                    markerHeight="7"
                    orient="auto-start-reverse"
                  >
                    <path
                      d="M 0 0 L 8 4 L 0 8 z"
                      fill={
                        name === "accent"
                          ? palette.accent
                          : name === "info"
                            ? palette.info
                            : name === "warning"
                              ? palette.warning
                              : name === "danger"
                                ? palette.danger
                                : palette.muted
                      }
                    />
                  </marker>
                ))}
              </defs>
              {placedEdges.map(({ edge, d, mx, my }, i) => {
                const color = edgeColor(edge.relationship);
                const markerId = `st-edge-${markerName(edge.relationship)}`;
                const edgeKey = `${edge.from_id}->${edge.to_id}`;
                const isHovered = hoverEdge === edgeKey;
                return (
                  <g
                    key={`${edge.from_id}-${edge.to_id}-${i}`}
                    onMouseEnter={() => setHoverEdge(edgeKey)}
                    onMouseLeave={() => setHoverEdge(null)}
                    className="transition-opacity"
                  >
                    <title>{edge.label ?? edge.relationship}</title>
                    <path
                      d={d}
                      fill="none"
                      stroke={color}
                      strokeWidth={isHovered ? 2.5 : 1.5}
                      opacity={isHovered ? 1 : 0.85}
                      markerEnd={`url(#${markerId})`}
                      className="transition-[stroke-width,opacity]"
                    />
                    {edge.label ? (
                      <text
                        x={mx}
                        y={my - 6}
                        textAnchor="middle"
                        fontSize={9}
                        fontWeight={700}
                        letterSpacing="0.08em"
                        fill={color}
                        stroke={palette.background}
                        strokeWidth={4}
                        paintOrder="stroke"
                        style={{ textTransform: "uppercase" }}
                      >
                        {edge.label}
                      </text>
                    ) : null}
                  </g>
                );
              })}
            </svg>

            {positioned.map((node) => {
              const meta = kindMeta(node.kind);
              const isSelected = node.id === selectedId;
              const isCurrent = node.current;
              const isEvent = node.kind === "event";
              const borderClass = isCurrent
                ? "border-warning/60 bg-warning/10"
                : isEvent
                  ? "border-line bg-surface-2"
                  : node.kind === "origin"
                    ? "breathe-glow border-accent/50 bg-accent/10"
                    : node.kind === "factcheck"
                      ? "border-info/40 bg-info/10"
                      : "border-line bg-surface";
              return (
                <button
                  key={node.id}
                  type="button"
                  onClick={() => setSelectedId(isSelected ? null : node.id)}
                  aria-pressed={isSelected}
                  aria-label={`${meta.label}: ${node.label}${
                    isSelected ? ", selected" : ""
                  }`}
                  title={node.label}
                  className={`absolute rounded-2xl border p-3 text-left transition-colors hover:border-accent/60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${
                    borderClass
                  } ${isSelected ? "ring-2 ring-accent/70" : ""}`}
                  style={{
                    left: node.x,
                    top: node.y,
                    width: NODE_W,
                    height: NODE_H,
                  }}
                >
                  <span className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-widest text-muted">
                    <span aria-hidden="true">{meta.icon}</span>
                    {meta.label}
                  </span>
                  <span className="mt-1 line-clamp-2 block text-sm font-semibold leading-tight text-foreground">
                    {node.label}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {positioned.length > 3 ? (
          <p className="border-t border-line px-5 py-2.5 text-[10px] font-semibold uppercase tracking-widest text-muted lg:hidden">
            ← scroll to see the full trail →
          </p>
        ) : null}

        <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 border-t border-line px-5 py-3">
          <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
            Legend
          </p>
          {LEGEND.map((item) => (
            <span
              key={item.rel}
              className="inline-flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-widest text-muted"
            >
              <span
                aria-hidden="true"
                className="h-1.5 w-1.5 rounded-full"
                style={{ background: edgeColor(item.rel) }}
              />
              {item.label}
            </span>
          ))}
        </div>
      </div>

      <aside
        className="min-h-[224px] rounded-3xl border border-line bg-surface p-5"
        aria-live="polite"
      >
        {selected ? (
          <div>
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-widest text-accent">
                  {kindMeta(selected.kind).label}
                  {selected.current ? " · the post you saw" : ""}
                </p>
                <h3 className="mt-1 text-base font-bold leading-tight text-foreground">
                  {selected.label}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedId(null)}
                aria-label="Close node panel"
                className="rounded-full border border-line bg-surface-2 px-2.5 py-1 text-[10px] font-bold uppercase tracking-widest text-muted hover:text-foreground"
              >
                ✕
              </button>
            </div>

            <dl className="mt-3 space-y-2 text-sm">
              {selected.published ? (
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Published</dt>
                  <dd className="text-right font-medium text-foreground">
                    {selected.published}
                  </dd>
                </div>
              ) : null}
              {selected.domain ? (
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Domain</dt>
                  <dd className="truncate text-right font-medium text-foreground">
                    {selected.domain}
                  </dd>
                </div>
              ) : null}
              {selected.detail ? (
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Detail</dt>
                  <dd className="text-right font-medium text-foreground">
                    {selected.detail}
                  </dd>
                </div>
              ) : null}
              {selected.url ? (
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">URL</dt>
                  <dd className="max-w-[170px] truncate text-right">
                    <a
                      href={selected.url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-info underline underline-offset-2 hover:text-info/80"
                    >
                      open source ↗
                    </a>
                  </dd>
                </div>
              ) : null}
            </dl>

            {incidentEdges.length > 0 ? (
              <div className="mt-4 border-t border-line pt-3">
                <p className="text-[10px] font-bold uppercase tracking-widest text-muted">
                  Relationships
                </p>
                <ul className="mt-2 space-y-3">
                  {incidentEdges.map((edge, i) => {
                    const other =
                      edge.from_id === selected.id
                        ? nodeById.get(edge.to_id)
                        : nodeById.get(edge.from_id);
                    const direction =
                      edge.from_id === selected.id ? "leads to" : "comes from";
                    return (
                      <li key={`${edge.from_id}-${edge.to_id}-${i}`}>
                        <div className="flex items-center gap-2">
                          <span
                            className="h-2 w-2 shrink-0 rounded-full"
                            style={{ background: edgeColor(edge.relationship) }}
                            aria-hidden="true"
                          />
                          <p className="text-xs font-semibold text-foreground">
                            {edge.label ?? edge.relationship}{" "}
                            <span className="font-normal text-muted">
                              {direction}{" "}
                              {other ? (
                                <button
                                  type="button"
                                  onClick={() => setSelectedId(other.id)}
                                  className="text-accent underline underline-offset-2 hover:text-accent/80"
                                >
                                  {other.label}
                                </button>
                              ) : (
                                "another source"
                              )}
                            </span>
                          </p>
                        </div>
                        {edge.evidence.length > 0 ? (
                          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-xs leading-relaxed text-muted">
                            {edge.evidence.map((e, j) => (
                              <li key={j}>{e}</li>
                            ))}
                          </ul>
                        ) : (
                          <p className="mt-1 pl-5 text-xs italic text-muted">
                            Relationship recorded by the engine without a
                            textual observation.
                          </p>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </div>
            ) : (
              <p className="mt-4 border-t border-line pt-3 text-xs italic text-muted">
                No recorded relationships point to or from this node.
              </p>
            )}

            <DnaInspection dimensions={selectedDna?.dimensions ?? []} />
          </div>
        ) : (
          <div className="flex h-full min-h-[180px] flex-col items-start justify-center">
            <p className="text-sm font-semibold text-foreground">
              Select a node
            </p>
            <p className="mt-1 text-xs leading-relaxed text-muted">
              Open its evidence: publication date, domain, source link, and
              every relationship that connects it — each with the observation
              that justifies it.
            </p>
          </div>
        )}
      </aside>
    </div>
  );
}
