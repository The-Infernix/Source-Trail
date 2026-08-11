import type { Investigation } from "./types";

/** Stable id of the bundled demo investigation, used to tell demo from real. */
export const MOCK_INVESTIGATION_ID = "demo-vizag-earthquake";

/**
 * Mock investigation used for the MVP demo.
 *
 * Scenario: an authentic 2024 earthquake photo from Japan is reused on
 * social media and presented as "today's earthquake in Vizag".
 *
 * No real API / search / AI is involved yet. This object is the exact shape
 * the future backend should eventually produce.
 */
export const mockInvestigation: Investigation = {
  id: MOCK_INVESTIGATION_ID,
  claim: "This photograph shows today's earthquake in Vizag.",
  entities: ["Vizag", "Earthquake", "Today"],
  assessment: "MISLEADING_CONTEXT",
  assessmentLabel: "Misleading Context",
  summary:
    "The media is authentic, but the current claim is misleading. The image was originally published in January 2024 covering a different earthquake.",
  originalSource: {
    label: "Original news photograph",
    date: "January 12, 2024",
    location: "Noto Peninsula, Japan",
    caption: "Rescue teams after the Noto Peninsula earthquake",
    source: "Kyodo News",
  },
  currentContext: {
    label: "Viral social post",
    date: "August 10, 2026",
    location: "Vizag, India",
    caption: "This photo shows today's earthquake in Vizag",
    source: "Instagram",
  },
  changes: [
    {
      dimension: "Date",
      original: "January 12, 2024",
      current: "August 10, 2026",
      type: "changed",
    },
    {
      dimension: "Location",
      original: "Noto Peninsula, Japan",
      current: "Vizag, India",
      type: "changed",
    },
    {
      dimension: "Caption",
      original: "Rescue teams after the Noto Peninsula earthquake",
      current: "This photo shows today's earthquake in Vizag",
      type: "changed",
    },
    {
      dimension: "Event",
      original: "Noto Peninsula earthquake",
      current: "Earthquake in Vizag",
      type: "changed",
    },
  ],
  trail: [
    {
      label: "Original photograph",
      detail: "Noto Peninsula earthquake — January 12, 2024",
      kind: "origin",
    },
    {
      label: "Kyodo News article",
      detail: "First publication using the photograph",
      kind: "article",
    },
    {
      label: "Facebook post",
      detail: "Photo reposted with new caption",
      kind: "social",
    },
    {
      label: "Instagram reel",
      detail: "Re-captioned as 'today's earthquake'",
      kind: "social",
    },
    {
      label: "Viral WhatsApp screenshot",
      detail: "Shared as breaking news — August 10, 2026",
      kind: "viral",
    },
  ],
  sourceIndependence: {
    conclusion:
      "4 posts appear to trace back to the same original source. These are not 4 independent confirmations.",
    posts: [
      { name: "WhatsApp forward", note: "Repost of the Instagram reel" },
      { name: "Instagram reel", note: "Repost of the Facebook post" },
      { name: "Facebook post", note: "Repost of the Kyodo News article" },
      { name: "Kyodo News article", note: "Original source" },
    ],
  },
  evidence: {
    primary: [
      {
        title: "Original Kyodo News article (January 12, 2024)",
        description:
          "The photograph first appeared in coverage of the Noto Peninsula earthquake in Japan in January 2024.",
        source: "Kyodo News",
      },
    ],
    supporting: [
      {
        title: "Independent reporting on the Noto earthquake",
        description:
          "Multiple reputable outlets covered the same January 2024 event, confirming the image's true origin and date.",
        source: "Reuters / BBC / NHK",
      },
    ],
    conflicting: [
      {
        title: "No credible reporting of a Vizag earthquake on August 10, 2026",
        description:
          "We could not find any reputable source reporting an earthquake in Vizag on the claimed date.",
      },
    ],
  },
  learning: {
    whatHappened:
      "This image is genuine, but it was originally published in January 2024 covering a different earthquake.",
    whyMisleading:
      "The current post re-assigns the image to a different event, date, and location — an example of false context.",
    techniques: ["Reverse-image search", "Source tracing", "Date comparison"],
    takeaway:
      "An authentic image does not automatically authenticate the claim attached to it.",
    nextTime: 'Ask: "Where did this image originally appear?"',
  },
};
