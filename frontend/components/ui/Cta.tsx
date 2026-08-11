import Link from "next/link";
import type { ReactNode } from "react";

type Variant = "primary" | "secondary" | "ghost";

const styles: Record<Variant, string> = {
  primary:
    "bg-orange-600 text-white shadow-sm hover:bg-orange-700 focus-visible:outline-orange-600",
  secondary:
    "border border-stone-300 bg-white text-stone-800 hover:border-stone-400 hover:bg-stone-50 focus-visible:outline-stone-400",
  ghost:
    "text-stone-600 hover:bg-stone-100 hover:text-stone-900 focus-visible:outline-stone-400",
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
