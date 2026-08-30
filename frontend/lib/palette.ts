/**
 * Single source of truth for the SourceTrail color palette in TS-land.
 *
 * The CSS variables in `app/globals.css` remain the source of truth for
 * Tailwind classes; components that need raw hex values for SVG fills, stops
 * or inline styles import these constants instead of hardcoding literals.
 */
export const palette = {
  background: "#0d0d0f",
  foreground: "#f5f5f5",
  surface: "#161619",
  surface2: "#1c1c20",
  line: "#26262b",
  muted: "#a1a1aa",
  accent: "#b4ff3a",
  info: "#6ea8ff",
  warning: "#ffb020",
  danger: "#ff5c5c",
} as const;
