import { MOCK_INVESTIGATION_ID, mockInvestigation } from "./mockInvestigation";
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

let cachedInvestigation: Investigation | null = null;

/**
 * Starts an investigation on the SourceTrail backend and returns the full
 * investigation contract (same schema as `lib/types.ts`).
 *
 * With `REAL_ENGINE=true` the backend runs the actual A -> F pipeline against
 * live web providers; otherwise it returns the bundled demo investigation.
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

/** Persists the latest investigation so the step screens can share it. */
export function storeInvestigation(investigation: Investigation): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(investigation));
  cachedInvestigation = investigation;
}

/** Reads the persisted investigation, if one exists for this session. */
export function getStoredInvestigation(): Investigation | null {
  if (typeof window === "undefined") return null;
  if (cachedInvestigation) return cachedInvestigation;
  const raw = window.sessionStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    cachedInvestigation = JSON.parse(raw) as Investigation;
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

/** True when the stored investigation is the bundled demo, not a real run. */
export function isDemoInvestigation(investigation: Investigation): boolean {
  return investigation.id === MOCK_INVESTIGATION_ID;
}

export { mockInvestigation };
