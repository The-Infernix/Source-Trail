"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import {
  absoluteUrl,
  storeInput,
  uploadMedia,
  type InvestigationInputType,
  type UploadMediaResult,
} from "./api";

export type InputMode = "screenshot" | "image" | "link" | "claim";

export const INPUT_MODES: {
  key: InputMode;
  label: string;
  icon: string;
  hint: string;
}[] = [
  {
    key: "screenshot",
    label: "Screenshot",
    icon: "📷",
    hint: "SourceTrail reads the image, text, platform and caption in one go.",
  },
  {
    key: "image",
    label: "Image",
    icon: "🖼️",
    hint: "Drop a photo or video still to find where it first appeared.",
  },
  {
    key: "link",
    label: "Link",
    icon: "🔗",
    hint: "Paste a post, article or message link you came across.",
  },
  {
    key: "claim",
    label: "Claim",
    icon: "✍️",
    hint: "Just the message — paste the claim or caption as you saw it.",
  },
];

export const TRACE_FOCUS_OPTIONS: {
  key: "origin" | "context" | "verify";
  question: string;
  hint: string;
}[] = [
  {
    key: "origin",
    question: "Where did this come from?",
    hint: "Find the earliest appearance and original source.",
  },
  {
    key: "context",
    question: "Has the context changed?",
    hint: "Compare dates, locations and captions between versions.",
  },
  {
    key: "verify",
    question: "What can actually be verified?",
    hint: "Sort the evidence into primary, supporting and conflicting.",
  },
];

export function toInputType(mode: InputMode): InvestigationInputType {
  if (mode === "link") return "url";
  if (mode === "claim") return "text";
  return mode;
}

/**
 * Shared state + actions for capturing an investigation input (screenshot,
 * image, link or claim). The Home hero and the Investigate step both render
 * their own UI over this hook so the two entry points behave identically.
 */
export function useInvestigationInput() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [mode, setMode] = useState<InputMode>("screenshot");
  const [value, setValue] = useState("");
  const [caption, setCaption] = useState("");
  const [uploaded, setUploaded] = useState<UploadMediaResult | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const isMediaMode = mode === "screenshot" || mode === "image";

  async function handleFiles(files: FileList | null) {
    const file = files?.[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setUploadError("Only image files can be uploaded.");
      return;
    }
    setUploadError(null);
    setUploading(true);
    try {
      const result = await uploadMedia(file);
      setUploaded(result);
      setValue(result.url);
    } catch {
      setUploadError(
        "Could not upload the image. Make sure the SourceTrail API is running on localhost:8000.",
      );
    } finally {
      setUploading(false);
    }
  }

  /**
   * Hands the input to the Investigation Workspace immediately — the
   * workspace runs the live A→G pipeline while the activity feed fills in.
   * The user never waits on the input screen.
   */
  function start() {
    if (submitting) return;
    setSubmitting(true);
    storeInput({
      type: toInputType(mode),
      content: value.trim(),
      text:
        isMediaMode
          ? caption.trim() || uploaded?.ocr_text.trim() || undefined
          : undefined,
    });
    router.push("/investigate/workspace");
  }

  function clearUpload() {
    setUploaded(null);
    setValue("");
  }

  return {
    mode,
    setMode,
    value,
    setValue,
    caption,
    setCaption,
    uploaded,
    uploading,
    uploadError,
    dragging,
    setDragging,
    submitting,
    isMediaMode,
    fileInputRef,
    handleFiles,
    start,
    clearUpload,
    absoluteUrl,
  };
}
