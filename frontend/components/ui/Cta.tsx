import Link from "next/link";
import type { ReactNode } from "react";

type Variant = "primary" | "secondary" | "ghost";

const styles: Record<Variant, string> = {
  primary:
    "bg-accent text-background shadow-[0_0_24px_rgb(180_255_58_/_0.18)] hover:bg-accent/90 active:scale-[0.98] focus-visible:outline-accent",
  secondary:
    "border border-line bg-surface text-foreground hover:border-white/25 hover:bg-surface-2 active:scale-[0.98] focus-visible:outline-line",
  ghost:
    "text-muted hover:bg-surface hover:text-foreground active:scale-[0.98] focus-visible:outline-line",
};

interface CtaProps {
  href: string;
  variant?: Variant;
  className?: string;
  children: ReactNode;
}

export default function Cta({
  href,
  variant = "primary",
  className = "",
  children,
}: CtaProps) {
  return (
    <Link
      href={href}
      className={`inline-flex h-11 items-center justify-center gap-2 rounded-full px-5 text-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 ${styles[variant]} ${className}`}
    >
      {children}
    </Link>
  );
}
