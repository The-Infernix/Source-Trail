"use client";

import { useSyncExternalStore } from "react";
import { getStoredInvestigation } from "./api";
import type { Investigation } from "./types";

const subscribe = () => () => {};

/**
 * Returns the investigation for this session — the one returned by the
 * backend and persisted after submit — or `null` when none exists yet.
 *
 * Never falls back to bundled content: step pages must only ever render the
 * investigation the user actually started.
 */
export function useInvestigation(): Investigation | null {
  return useSyncExternalStore(
    subscribe,
    () => getStoredInvestigation(),
    () => null,
  );
}
