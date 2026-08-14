import { ViewTransition } from "react";
import type { ReactNode } from "react";

/**
 * Directional route transition. Links tagged nav-forward/nav-back slide the
 * page content left/right; untyped navigations crossfade to nothing (they
 * don't animate). Wraps each page's content, not the layout.
 */
export default function PageTransition({ children }: { children: ReactNode }) {
  return (
    <ViewTransition
      enter={{
        "nav-forward": "nav-forward",
        "nav-back": "nav-back",
        default: "none",
      }}
      exit={{
        "nav-forward": "nav-forward",
        "nav-back": "nav-back",
        default: "none",
      }}
      default="none"
    >
      {children}
    </ViewTransition>
  );
}
