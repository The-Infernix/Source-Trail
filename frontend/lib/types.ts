export type Assessment =
  | "SUPPORTED"
  | "MISLEADING_CONTEXT"
  | "CONTRADICTED"
  | "UNVERIFIED"
  | "INSUFFICIENT_EVIDENCE"
  | "NO_VERDICT";

export interface ContextPoint {
  dimension: string;
  original: string;
  current: string;
  type: "changed" | "missing" | "same";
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

export interface Investigation {
  id: string;
  claim: string;
  entities: string[];
  assessment: Assessment;
  assessmentLabel: string;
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
  sourceIndependence: {
    conclusion: string;
    posts: { name: string; note: string }[];
  };
  evidence: EvidenceGroups;
  learning: {
    whatHappened: string;
    whyMisleading: string;
    techniques: string[];
    takeaway: string;
    nextTime: string;
  };
}
