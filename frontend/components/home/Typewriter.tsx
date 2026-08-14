"use client";

import { useEffect, useState } from "react";

const PHRASES = [
  "This photo shows the damage after the storm!",
  "They're saying this is from today — is it?",
  "Same video, but from 2014, not last month.",
  "The caption doesn't match what's in the image.",
];

function useTypewriter(): { text: string; done: boolean } {
  const [index, setIndex] = useState(0);
  const [count, setCount] = useState(0);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    const phrase = PHRASES[index % PHRASES.length];
    const timeout = deleting
      ? Math.max(18, phrase.length - count) * 18
      : count >= phrase.length
        ? 2200
        : 34 + Math.random() * 40;
    const id = setTimeout(() => {
      if (!deleting && count >= phrase.length) {
        setDeleting(true);
        return;
      }
      if (deleting && count === 0) {
        setDeleting(false);
        setIndex((i) => (i + 1) % PHRASES.length);
        return;
      }
      setCount((c) => c + (deleting ? -1 : 1));
    }, timeout);
    return () => clearTimeout(id);
  }, [count, deleting, index]);

  return { text: PHRASES[index % PHRASES.length].slice(0, count), done: !deleting && count === PHRASES[index % PHRASES.length].length };
}

export default function Typewriter() {
  const { text, done } = useTypewriter();

  return (
    <span className="font-mono text-sm text-muted sm:text-base">
      <span className="text-accent">&gt;</span> {text}
      <span
        className={`ml-0.5 inline-block h-4 w-2 translate-y-0.5 bg-accent ${
          done ? "animate-[caret-blink_1s_step-end_infinite]" : ""
        }`}
        aria-hidden="true"
      />
    </span>
  );
}
