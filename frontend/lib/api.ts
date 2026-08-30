import { normalizeInvestigation } from "./guidance";
import type { Investigation } from "./types";

export type InvestigationInputType = "text" | "image" | "screenshot" | "url";

export interface InvestigationInput {
  type: InvestigationInputType;
  content: string;
  /** Optional caption / OCR text for image and screenshot input. */
  text?: string;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const STORAGE_KEY = "sourcetrail:investigation";
const INPUT_KEY = "sourcetrail:input";
const TRACE_FOCUS_KEY = "sourcetrail:trace-focus";

let cachedInvestigation: Investigation | null = null;

/**
 * Starts an investigation on the SourceTrail backend and returns the full
 * investigation contract (same schema as `lib/types.ts`).
 *
 * The backend always runs the real A -> F pipeline against live web
 * providers. There is no bundled demo.
 */
export async function createInvestigation(
  input: InvestigationInput,
): Promise<Investigation> {
  const response = await fetch(`${API_URL}/api/investigations`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!response.ok) {
    throw new Error(`Investigation API failed: ${response.status}`);
  }
  return (await response.json()) as Investigation;
}

/** Metadata for a locally uploaded image, returned by POST /api/uploads. */
export interface UploadMediaResult {
  id: string;
  filename: string;
  url: string;
  content_type: string;
  size: number;
  sha256: string;
  perceptual_hash: string;
  ocr_text: string;
}

/**
 * Uploads a local image file to the SourceTrail backend so it can be
 * reverse-image-searched. Returns the served URL + hashes + optional OCR.
 */
export async function uploadMedia(file: File): Promise<UploadMediaResult> {
  const formData = new FormData();
  formData.append("file", file, file.name);
  const response = await fetch(`${API_URL}/api/uploads`, {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    throw new Error(`Upload API failed: ${response.status}`);
  }
  return (await response.json()) as UploadMediaResult;
}

/** Resolves a backend-relative URL (e.g. `/uploads/abc.png`) to an absolute one. */
export function absoluteUrl(path: string): string {
  if (/^https?:\/\//.test(path)) return path;
  return `${API_URL}${path.startsWith("/") ? path : `/${path}`}`;
}

/** Persists the latest investigation so the step screens can share it. */
export function storeInvestigation(investigation: Investigation): void {
  if (typeof window === "undefined") return;
  const normalized = normalizeInvestigation(investigation);
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(normalized));
  cachedInvestigation = normalized;
}

/** Reads the persisted investigation, if one exists for this session. */
export function getStoredInvestigation(): Investigation | null {
  if (typeof window === "undefined") return null;
  if (cachedInvestigation) return cachedInvestigation;
  const raw = window.sessionStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    cachedInvestigation = normalizeInvestigation(
      JSON.parse(raw) as Investigation,
    );
    return cachedInvestigation;
  } catch {
    return null;
  }
}

/** Persists the submitted input so the progress screen can re-run it. */
export function storeInput(input: InvestigationInput): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.setItem(INPUT_KEY, JSON.stringify(input));
}

/** Reads the last submitted input, if any. */
export function getStoredInput(): InvestigationInput | null {
  if (typeof window === "undefined") return null;
  const raw = window.sessionStorage.getItem(INPUT_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as InvestigationInput;
  } catch {
    return null;
  }
}

/** Clears the current session's investigation, input and focus. */
export function clearStored(): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.removeItem(STORAGE_KEY);
  window.sessionStorage.removeItem(INPUT_KEY);
  window.sessionStorage.removeItem(TRACE_FOCUS_KEY);
  window.sessionStorage.removeItem(DECISION_KEY);
  cachedInvestigation = null;
}

export type TraceFocus = "origin" | "context" | "verify";

const DECISION_KEY = "sourcetrail:decision";

export interface UserDecision {
  stance: string;
  reasoning: string;
}

/** Persists the user's own decision + reasoning for this investigation. */
export function storeDecision(decision: UserDecision): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.setItem(DECISION_KEY, JSON.stringify(decision));
}

/** Reads the user's own decision, if one was recorded this session. */
export function getStoredDecision(): UserDecision | null {
  if (typeof window === "undefined") return null;
  const raw = window.sessionStorage.getItem(DECISION_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserDecision;
  } catch {
    return null;
  }
}

/** Persists what the user chose to focus the investigation on. */
export function storeTraceFocus(focus: TraceFocus): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.setItem(TRACE_FOCUS_KEY, focus);
}

/** Reads the chosen trace focus, if one was selected this session. */
export function getTraceFocus(): TraceFocus | null {
  if (typeof window === "undefined") return null;
  const raw = window.sessionStorage.getItem(TRACE_FOCUS_KEY);
  if (raw === "origin" || raw === "context" || raw === "verify") return raw;
  return null;
}
