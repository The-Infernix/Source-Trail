import Link from "next/link";

import Header from "@/components/Header";
import PageTransition from "@/components/PageTransition";
import InvestigationWorkspace from "@/components/workspace/InvestigationWorkspace";

export default function WorkspacePage() {
  return (
    <PageTransition>
      <div className="flex flex-1 flex-col">
      <Header />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-10 sm:px-6">
        <InvestigationWorkspace />
      </main>
      <footer className="border-t border-line">
        <div className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-6 sm:px-6">
          <p className="text-xs text-muted">
            SourceTrail · Don&apos;t just check the claim. Trace the story.
          </p>
          <div className="flex items-center gap-4">
            <Link
              href="/investigate/learn"
              className="text-xs font-semibold text-muted transition-colors hover:text-foreground"
            >
              What did you learn?
            </Link>
            <Link
              href="/investigate/share"
              className="text-xs font-semibold text-muted transition-colors hover:text-foreground"
            >
              Share this investigation
            </Link>
          </div>
        </div>
      </footer>
      </div>
    </PageTransition>
  );
}
