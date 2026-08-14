export type Assessment =
  | "SUPPORTED"
  | "MISLEADING_CONTEXT"
  | "CONTRADICTED"
  | "UNVERIFIED"
  | "INSUFFICIENT_EVIDENCE"
  | "NO_VERDICT";

/**
 * Whether Phase E actually performed a context comparison. "INSUFFICIENT"
 * means no reliable origin was established (no source was verified as the
 * same media), so the trail is discovery-only and context was not compared.
 */
export type ContextStatus = "COMPARED" | "INSUFFICIENT";

export interface ContextPoint {
  dimension: string;
  original: string;
  current: string;
  type: "changed" | "missing" | "same";
}

/** Level 1 of the Independence Lens: every source found on the trail. */
export interface LensSource {
  name: string;
  domain?: string;
  role?: string;
}

/** Level 2 of the Independence Lens: sources grouped by publisher. */
export interface LensPublisher {
  publisher: string;
  sourceCount: number;
  independent: boolean;
}

/** Level 3 of the Independence Lens: a distinct independent evidence group. */
export interface IndependentGroup {
  publisher: string;
  evidenceTypes: string[];
  note?: string;
}

/**
 * The three-level Independence Lens.
 *
 * Sources != Publishers != Independent evidence groups. Several websites
 * repeating the same source are not several confirmations.
 */
export interface SourceIndependence {
  conclusion: string;
  sources: LensSource[];
  publishers: LensPublisher[];
  groups: IndependentGroup[];
}

/** The one evidence-backed next action handed to the user. */
export interface YourPart {
  headline: string;
  why: string;
  basis: string;
  linksTo: string;
}

export interface ChecklistItem {
  text: string;
  evidence: string[];
  verified: boolean;
}

/** What we verified vs what we couldn't verify. */
export interface EvidenceChecklist {
  verified: ChecklistItem[];
  notVerified: ChecklistItem[];
}

export interface TrailNode {
  label: string;
  detail?: string;
  kind: "origin" | "article" | "social" | "viral";
}

export interface EvidenceItem {
  title: string;
  description: string;
  source?: string;
  url?: string;
}

export interface EvidenceGroups {
  primary: EvidenceItem[];
  supporting: EvidenceItem[];
  conflicting: EvidenceItem[];
}

export type GuidanceConfidence = "HIGH" | "MODERATE" | "LOW";

export interface GuidanceStatement {
  text: string;
  confidence: GuidanceConfidence;
  basis: string;
  kind: string;
}

export interface GuidanceBoundary {
  no_verdict: string;
  no_intent: string;
  significance_is_yours: string;
}

export interface GuidanceBlock {
  statements: GuidanceStatement[];
  uncertainties: string[];
  boundary: GuidanceBoundary;
  guidedQuestion: string;
  actions: string[];
}

export interface Investigation {
  id: string;
  claim: string;
  entities: string[];
  assessment: Assessment;
  assessmentLabel: string;
  contextStatus: ContextStatus;
  summary: string;
  originalSource: {
    label: string;
    date: string;
    location: string;
    caption: string;
    source: string;
  };
  currentContext: {
    label: string;
    date: string;
    location: string;
    caption: string;
    source: string;
  };
  changes: ContextPoint[];
  trail: TrailNode[];
  sourceIndependence: SourceIndependence;
  evidence: EvidenceGroups;
  learning: {
    whatHappened: string;
    whyMisleading: string;
    techniques: string[];
    takeaway: string;
    nextTime: string;
  };
  guidance: GuidanceBlock;
  yourPart: YourPart;
  checklist: EvidenceChecklist;
}
