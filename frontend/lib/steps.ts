export interface Step {
  key: string;
  label: string;
  href: string;
}

export const STEPS: Step[] = [
  { key: "input", label: "Input", href: "/investigate" },
  { key: "review", label: "Claim", href: "/investigate/review" },
  { key: "progress", label: "Investigate", href: "/investigate/progress" },
  { key: "trace", label: "Trace", href: "/investigate/trace" },
  { key: "context", label: "Context", href: "/investigate/context" },
  { key: "verify", label: "Verify", href: "/investigate/verify" },
  { key: "result", label: "Result", href: "/investigate/result" },
  { key: "learn", label: "Learn", href: "/investigate/learn" },
];

export function getStepIndex(key: string): number {
  const i = STEPS.findIndex((s) => s.key === key);
  return i === -1 ? 0 : i;
}
