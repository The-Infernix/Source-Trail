import type {
  EvidenceChecklist,
  GuidanceBlock,
  GuidanceConfidence,
  Investigation,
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
  };
}

/**
 * Heals sessions persisted before v0.3, whose `sourceIndependence` still has
 * the old `posts` shape instead of the three-level lens.
 */
function fallbackIndependence(inv: Investigation): SourceIndependence {
  const existing = inv.sourceIndependence as SourceIndependence | undefined;
  if (existing && Array.isArray(existing.sources)) return existing;
  return {
    conclusion: "Source independence is shown for new investigations.",
    sources: [],
    publishers: [],
    groups: [],
  };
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

export const confidenceMeta: Record<
  GuidanceConfidence,
  { label: string; dot: string; badge: string }
> = {
  HIGH: {
    label: "Strongly supported by independent sources",
    dot: "bg-emerald-500",
    badge: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  },
  MODERATE: {
    label: "Supported by the original source",
    dot: "bg-sky-500",
    badge: "bg-sky-50 text-sky-800 ring-sky-200",
  },
  LOW: {
    label: "Limited supporting evidence",
    dot: "bg-amber-500",
    badge: "bg-amber-50 text-amber-800 ring-amber-200",
  },
};
