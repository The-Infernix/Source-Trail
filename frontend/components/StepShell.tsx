import type { ReactNode } from "react";
import Header from "./Header";

interface StepShellProps {
  step?: string;
  eyebrow: string;
  title: ReactNode;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
}

export default function StepShell({
  step,
  eyebrow,
  title,
  subtitle,
  children,
  footer,
}: StepShellProps) {
  return (
    <div className="flex flex-1 flex-col">
      <Header step={step} />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-10 sm:px-6">
        <p className="text-sm font-semibold uppercase tracking-widest text-accent">
          {eyebrow}
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-foreground">
          {title}
        </h1>
        {subtitle ? (
          <p className="mt-3 max-w-xl text-base leading-relaxed text-muted">
            {subtitle}
          </p>
        ) : null}
        <div className="mt-8">{children}</div>
      </main>
      {footer ? (
        <footer className="border-t border-line">
          <div className="mx-auto flex w-full max-w-3xl flex-wrap items-center justify-between gap-3 px-4 py-5 sm:px-6">
            {footer}
          </div>
        </footer>
      ) : null}
    </div>
  );
}
