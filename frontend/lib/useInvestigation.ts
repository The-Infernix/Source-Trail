"use client";

import { useSyncExternalStore } from "react";
import { getStoredInvestigation, mockInvestigation } from "./api";
import type { Investigation } from "./types";

const subscribe = () => () => {};

/**
 * Returns the investigation for this session: the one returned by the backend
 * (persisted after submit), or the bundled mock when there is none yet.
 */
export function useInvestigation(): Investigation {
  return useSyncExternalStore(
    subscribe,
    () => getStoredInvestigation() ?? mockInvestigation,
    () => mockInvestigation,
  );
}
