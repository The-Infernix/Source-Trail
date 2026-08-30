"use client";

import { motion, useReducedMotion, type Variants } from "motion/react";
import type { ReactNode } from "react";

const variants: Variants = {
  hidden: {
    opacity: 0,
    y: 24,
    filter: "blur(6px)",
  },
  visible: (delay: number) => ({
    opacity: 1,
    y: 0,
    filter: "blur(0px)",
    transition: {
      duration: 0.6,
      ease: [0.16, 1, 0.3, 1],
      delay,
    },
  }),
};

interface RevealProps {
  children: ReactNode;
  className?: string;
  /** Seconds to delay the reveal after it scrolls into view. */
  delay?: number;
}

/**
 * Scroll-triggered fade + rise + blur reveal. Wraps sections and cards so
 * content assembles on screen instead of appearing all at once.
 */
export default function Reveal({
  children,
  className,
  delay = 0,
}: RevealProps) {
  const prefersReduced = useReducedMotion();
  if (prefersReduced) {
    return <div className={className}>{children}</div>;
  }
  return (
    <motion.div
      className={className}
      variants={variants}
      custom={delay}
      initial="hidden"
      whileInView="visible"
      viewport={{ once: true, margin: "-10% 0px -10% 0px" }}
    >
      {children}
    </motion.div>
  );
}
