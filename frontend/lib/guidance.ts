import type {
  ClaimComponent,
  EvidenceChecklist,
  EvidenceGraph,
  EvidenceIntelligence,
  GuidanceBlock,
  Investigation,
  SearchTransparency,
  SourceIndependence,
  YourPart,
} from "./types";

export type GuidanceShape = "changed" | "consistent" | "insufficient";

const defaultBoundary = {
  no_verdict: "SourceTrail does not declare whether this claim is true or false.",
  no_intent:
    "We do not attribute intent — we do not say anyone 'wanted to deceive'.",
  significance_is_yours:
    "Whether the differences matter for the claim is for you to judge.",
};

/**
 * Rebuilds a minimal Phase G guidance block for investigations that were
 * persisted before Phase G shipped (they have no `guidance` field yet).
 *
 * The reconstruction is derived from the fields A–F already stored — status,
 * changes and evidence — so the Result and Learn pages always see a complete
 * `guidance` object. v0.3 the same healing extends to `yourPart` and
 * `checklist`, which older session data does not have.
 */
export function normalizeInvestigation(
  inv: Investigation,
): Investigation {
  return {
    ...inv,
    guidance: inv.guidance ?? fallbackGuidance(inv),
    yourPart: inv.yourPart ?? fallbackYourPart(inv),
    checklist: inv.checklist ?? fallbackChecklist(inv),
    sourceIndependence: fallbackIndependence(inv),
    graph: inv.graph ?? fallbackGraph(inv),
    claimComponents: inv.claimComponents ?? fallbackClaimComponents(inv),
    search: inv.search ?? fallbackSearch(),
    intelligence: inv.intelligence ?? fallbackIntelligence(),
  };
}

/**
 * Builds a minimal linear evidence graph from the flattened `trail` for
 * sessions persisted before the graph contract shipped.
 */
function fallbackGraph(inv: Investigation): EvidenceGraph {
  const nodes = inv.trail.map((node, i) => ({
    id: node.id ?? `src_${String(i).padStart(4, "0")}`,
    label: node.label,
    kind: node.kind,
    detail: node.detail,
    url: node.url,
    domain: node.domain,
    published: node.published,
    current: i === inv.trail.length - 1,
  }));
  const edges = nodes.slice(1).map((node, i) => ({
    from_id: nodes[i].id,
    to_id: node.id,
    relationship: i === 0 ? "SAME_MEDIA" : "REPOST_OF",
    label: i === 0 ? "same media" : "reposted as",
    confidence: 0,
    evidence: [] as string[],
  }));
  return { nodes, edges };
}

/**
 * Derives a best-effort claim decomposition for older sessions whose payload
 * predates claim components. This is only ever a presentation fallback; new
 * investigations carry the engine's own decomposition.
 */
function fallbackClaimComponents(inv: Investigation): ClaimComponent[] {
  const parts: ClaimComponent[] = [];
  const text = inv.claim ?? "";
  if (/(photo|photograph|picture|image|screenshot|video|footage|clip)/i.test(text)) {
    parts.push({
      id: "comp_00",
      dimension: "image_identity",
      label: "Image identity",
      value: "the media is claimed to show the subject of the claim",
      status: "asserted",
    });
  }
  const candidates = [
    { id: "comp_01", dimension: "location", label: "Location", value: inv.originalSource?.location },
    { id: "comp_02", dimension: "date", label: "Date", value: inv.originalSource?.date },
    { id: "comp_03", dimension: "event", label: "Event", value: undefined },
    { id: "comp_04", dimension: "attribution", label: "Attribution", value: undefined },
  ];
  for (const c of candidates) {
    parts.push({
      id: c.id,
      dimension: c.dimension,
      label: c.label,
      value: c.value && c.value.trim() ? c.value : "unknown",
      status: c.value && c.value.trim() ? "asserted" : "unknown",
    });
  }
  return parts;
}

function fallbackSearch(): SearchTransparency {
  return {
    queries: [],
    providers: [],
    notes: [],
    sourceCount: 0,
    imageMatchCount: 0,
  };
}

/**
 * Heals sessions persisted before v0.3, whose `sourceIndependence` still has
 * the old `posts` shape instead of the three-level lens. Also backfills the
 * v0.5 Level-4 lineage fields for payloads persisted before Independence 2.0.
 */
function fallbackIndependence(inv: Investigation): SourceIndependence {
  const existing = inv.sourceIndependence as SourceIndependence | undefined;
  if (existing && Array.isArray(existing.sources)) {
    return {
      ...existing,
      lineageCount: existing.lineageCount ?? 0,
      independentGroupCount: existing.independentGroupCount ?? 0,
      lineages: existing.lineages ?? [],
      lineageGraph: existing.lineageGraph ?? [],
    };
  }
  return {
    conclusion: "Source independence is shown for new investigations.",
    sources: [],
    publishers: [],
    groups: [],
    lineageCount: 0,
    independentGroupCount: 0,
    lineages: [],
    lineageGraph: [],
  };
}

/**
 * The Evidence Intelligence block predates older persisted sessions. It is
 * always real evidence or nothing: empty lists, never fabricated objects.
 */
function fallbackIntelligence(): EvidenceIntelligence {
  return { objects: [], dna: [], narrative: [], counterEvidence: [] };
}

function fallbackYourPart(inv: Investigation): YourPart {
  if (inv.contextStatus === "INSUFFICIENT") {
    return {
      headline: "Look for where this media first appeared",
      why: "No discovered source could be verified as the same media, so the first step is finding who originally posted it.",
      basis: "E origin_found=False",
      linksTo: "Trace",
    };
  }
  if (inv.changes.length > 0) {
    const dimensions = inv.changes.map((c) => c.dimension).join(", ");
    return {
      headline: "Open the earliest verified version in the trail",
      why: `Because the ${dimensions} changed, the earliest version shows what was reused before this caption.`,
      basis: "F findings (reconstructed from stored context)",
      linksTo: inv.trail[0]?.label ?? "Trace",
    };
  }
  return {
    headline: "Check the claim's facts against an independent source",
    why: "The context matched the earliest version we found — the open question is the claim itself, not the context.",
    basis: "E: 0 dimension changes",
    linksTo: "Verify",
  };
}

function fallbackChecklist(inv: Investigation): EvidenceChecklist {
  if (inv.contextStatus === "INSUFFICIENT") {
    return {
      verified: [],
      notVerified: [
        {
          text: "We could not verify where or when this media first appeared.",
          evidence: [],
          verified: false,
        },
        {
          text: "A reliable earlier version of this media was not established.",
          evidence: [],
          verified: false,
        },
      ],
    };
  }
  if (inv.changes.length > 0) {
    const evidenceLabels = inv.evidence.primary
      .concat(inv.evidence.supporting)
      .map((item) => item.title)
      .filter(Boolean);
    return {
      verified: inv.changes.map((change) => ({
        text: `We verified the ${change.dimension} changed from '${change.original}' to '${change.current}'.`,
        evidence: evidenceLabels,
        verified: true,
      })),
      notVerified: [],
    };
  }
  return {
    verified: [
      {
        text: "We verified the media matches the earliest version we found.",
        evidence: [],
        verified: true,
      },
    ],
    notVerified: [
      {
        text: "Consistent context does not verify the claim's accuracy.",
        evidence: [],
        verified: false,
      },
    ],
  };
}

function fallbackGuidance(inv: Investigation): GuidanceBlock {
  if (inv.contextStatus === "INSUFFICIENT") {
    return {
      statements: [
        {
          text:
            "No discovered source could be verified as the same media, so we could not compare an earlier version of it.",
          confidence: "LOW",
          basis: "E origin_found=False",
          kind: "provenance",
        },
      ],
      uncertainties: [
        "A reliable earlier version of this media was not established.",
      ],
      boundary: defaultBoundary,
      guidedQuestion:
        "Can you find where this media first appeared, or who originally posted it?",
      actions: [
        "Open the articles about the claim (shown as discovery only)",
        "Look for the media on the original platform or archive",
      ],
    };
  }
  if (inv.changes.length > 0) {
    const dimensions = inv.changes.map((c) => c.dimension).join(", ");
    return {
      statements: inv.changes.map((change) => ({
        text: `The ${change.dimension} changed from '${change.original}' to '${change.current}'.`,
        confidence: "MODERATE" as const,
        basis: `F finding '${change.dimension}' (reconstructed from stored context)`,
        kind: "context_change" as const,
      })),
      uncertainties: [],
      boundary: defaultBoundary,
      guidedQuestion: `Does the change in ${dimensions} matter for what this media is being used to say?`,
      actions: [
        "Open the earliest verified version linked in the trail",
        "Compare the captions yourself",
        "Look for who first shared the media with this new context",
      ],
    };
  }
  return {
    statements: [
      {
        text:
          "The media you submitted matches the earliest verified version we found; their context is consistent.",
        confidence: "MODERATE",
        basis: "E: 0 dimension changes (reconstructed from stored context)",
        kind: "context_consistent",
      },
    ],
    uncertainties: [
      "Consistent context does not verify the claim's accuracy.",
    ],
    boundary: defaultBoundary,
    guidedQuestion: "Is the claim itself accurate?",
    actions: [
      "Check the claim's facts against an independent source",
      "Verify who is saying it and why",
    ],
  };
}

/**
 * The observable shape of the investigation, derived from Phase G output.
 *
 * "insufficient" = no reliable origin, so nothing was compared.
 * "consistent"  = compared, no context changes (benign reuse).
 * "changed"     = compared, evidence-backed context changes found.
 */
export function getGuidanceShape(inv: Investigation): GuidanceShape {
  if (inv.contextStatus === "INSUFFICIENT") return "insufficient";
  const hasChange = (inv.guidance?.statements ?? []).some(
    (s) => s.kind === "context_change",
  );
  return hasChange ? "changed" : "consistent";
}
