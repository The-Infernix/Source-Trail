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

/**
 * Richer drift semantics than the original three-value set. "changed" keeps
 * the broad meaning; the rest record the specific drift a dimension showed.
 */
export interface ContextPoint {
  dimension: string;
  original: string;
  current: string;
  type:
    | "same"
    | "changed"
    | "missing"
    | "added"
    | "conflicting"
    | "unknown"
    | "reframing";
}

export type ClaimComponentStatus = "asserted" | "implicit" | "unknown";

/**
 * One atomic, independently investigable part of the claim. `status` records
 * whether the claim asserts a value for this dimension, implies one, or
 * leaves it unstated — never whether the value is true or false.
 */
export interface ClaimComponent {
  id: string;
  dimension: string;
  label: string;
  value: string;
  status: ClaimComponentStatus;
}

/** A node in the evidence graph (one provenance stop or the claim event). */
export interface GraphNode {
  id: string;
  label: string;
  kind: string;
  detail?: string;
  url?: string;
  domain?: string;
  published?: string;
  current: boolean;
}

/** A relationship between two evidence-graph nodes, with its evidence. */
export interface GraphEdge {
  from_id: string;
  to_id: string;
  relationship: string;
  label?: string;
  confidence: number;
  evidence: string[];
}

export interface EvidenceGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

/** How the engine searched, so the user can inspect and learn from it. */
export interface SearchTransparency {
  queries: string[];
  providers: string[];
  notes: string[];
  sourceCount: number;
  imageMatchCount: number;
}

/** Level 1 of the Independence Lens: every source found on the trail. */
export interface LensSource {
  name: string;
  domain?: string;
  role?: string;
  url?: string;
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
  /** v0.5 Independence 2.0: Level 4 reporting lineages + their tree. */
  lineageCount?: number;
  independentGroupCount?: number;
  lineages?: ReportingLineage[];
  lineageGraph?: LineageNode[];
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
  id?: string;
  url?: string;
  published?: string;
  domain?: string;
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
  /** v0.4 graph-aware additions; absent in older persisted sessions. */
  claimComponents?: ClaimComponent[];
  graph?: EvidenceGraph;
  search?: SearchTransparency;
  /** v0.5 Evidence Intelligence additions; absent in older persisted sessions. */
  intelligence?: EvidenceIntelligence;
}

// ---------------------------------------------------------------------------
// Phase 2 — Evidence Intelligence (mirrors the backend schema contract)
// ---------------------------------------------------------------------------

export type EvidenceType =
  | "IMAGE"
  | "TEXT"
  | "ARTICLE"
  | "SOCIAL_POST"
  | "VIDEO"
  | "SOURCE"
  | "CLAIM"
  | "CLAIM_COMPONENT"
  | "EVENT"
  | "LOCATION"
  | "PERSON"
  | "ORGANIZATION";

export type EvidenceRelationship =
  | "SUPPORTS"
  | "CONFLICTS"
  | "DERIVED_FROM"
  | "COPIED_FROM"
  | "SIMILAR_TO"
  | "REFERENCES"
  | "PUBLISHED_BY"
  | "REPOSTED_AS"
  | "CONTEXT_CHANGED"
  | "TEMPORALLY_PRECEDES";

/**
 * How a finding was produced. "OBSERVED" is directly seen; "REPORTED" is what
 * a source says; "DERIVED" follows from comparing observed data; "INFERRED"
 * is a cautious reading; "UNKNOWN" means no basis.
 */
export type EvidenceLevel =
  | "OBSERVED"
  | "DERIVED"
  | "REPORTED"
  | "INFERRED"
  | "UNKNOWN";

/** A first-class piece of evidence with its relationships and provenance. */
export interface EvidenceObject {
  id: string;
  type: EvidenceType;
  source?: string;
  timestamp?: string;
  content?: string;
  relationship?: string;
  provenance: string[];
  observations: string[];
  context: string[];
  supporting: string[];
  conflicting: string[];
  uncertainty: string[];
  retrieved_at?: string;
  provider?: string;
  perceptual_hash?: string;
  similarity?: number;
  cached: boolean;
}

/** One Evidence DNA dimension — a contextual alignment, never truth. */
export interface DnaDimension {
  key: string;
  label: string;
  alignment?: number;
  level: EvidenceLevel;
  outcome: string;
  observation: string;
  comparison?: string;
  uncertainty?: string;
  evidence: string[];
}

/** The DNA of one evidence object: per-dimension alignments + explanation. */
export interface EvidenceDna {
  node_id: string;
  label: string;
  dimensions: DnaDimension[];
}

/** One node in the reporting-lineage tree, fully inspectable. */
export interface LineageNode {
  id: string;
  label: string;
  kind: "origin" | "publisher" | "source";
  publisher?: string;
  url?: string;
  published?: string;
  retrieved_at?: string;
  source_type?: string;
  relationship?: string;
  parent_id?: string;
  evidence_contribution?: string;
  independent?: boolean;
}

/**
 * Sources that ultimately derive from the same underlying reporting.
 * Repeated copies of one original report are one lineage, not several
 * independent confirmations.
 */
export interface ReportingLineage {
  id: string;
  root: string;
  publisherCount: number;
  sourceCount: number;
  independent: boolean;
  note?: string;
}

/** One chronological stage in the media's narrative mutation trail. */
export interface NarrativeStage {
  index: number;
  date?: string;
  label: string;
  caption?: string;
  claim?: string;
  source?: string;
  published?: string;
  media?: string;
  changes: string[];
}

/**
 * A thing that could reasonably change the current investigation: a search
 * target derived from this investigation's actual gaps, never a fabricated
 * finding and never a truth verdict.
 */
export interface CounterEvidenceItem {
  id: string;
  title: string;
  why: string;
  basis: string;
}

/** The Phase 2 evidence-intelligence block of the investigation contract. */
export interface EvidenceIntelligence {
  objects: EvidenceObject[];
  dna: EvidenceDna[];
  narrative: NarrativeStage[];
  counterEvidence: CounterEvidenceItem[];
}
