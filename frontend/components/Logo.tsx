import Link from "next/link";

export default function Logo({ className = "" }: { className?: string }) {
  return (
    <Link
      href="/"
      className={`group inline-flex items-center gap-2 ${className}`}
    >
      <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-accent font-bold text-background shadow-[0_0_20px_rgb(180_255_58_/_0.25)] transition-transform group-hover:-rotate-6 group-hover:scale-105">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="logo-trail h-4.5 w-4.5"
          aria-hidden="true"
        >
          <circle cx="6" cy="5" r="2" />
          <circle cx="18" cy="12" r="2" />
          <circle cx="6" cy="19" r="2" />
          <path className="logo-path" d="M6 7v10M8 6l8 5M16 13l-8 5" />
        </svg>
      </span>
      <span className="text-lg font-semibold tracking-tight text-foreground">
        Source<span className="text-accent">Trail</span>
      </span>
    </Link>
  );
}
