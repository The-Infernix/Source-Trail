import Header from "@/components/Header";
import PageTransition from "@/components/PageTransition";
import Typewriter from "@/components/home/Typewriter";
import HeroDropzone from "@/components/home/HeroDropzone";
import Reveal from "@/components/motion/Reveal";
import SpotlightCard from "@/components/motion/SpotlightCard";
import Cta from "@/components/ui/Cta";

const modules = [
  {
    step: "TRACE",
    icon: "🧬",
    title: "Where did this come from?",
    body: "Drop a screenshot or paste a link — SourceTrail walks the story backwards to the earliest appearance it can find.",
  },
  {
    step: "CONTEXT",
    icon: "🧩",
    title: "What changed along the way?",
    body: "Compare dates, locations, captions and claims between the original and the viral version.",
  },
  {
    step: "VERIFY",
    icon: "🔎",
    title: "What evidence supports it?",
    body: "Primary, supporting and conflicting evidence — organized so you can judge for yourself.",
  },
];

const stats = [
  { value: "77%", label: "encounter misleading info at least sometimes" },
  { value: "74%", label: "saw authentic media used with misleading context" },
  { value: "49%", label: "say verification takes too much time" },
  { value: "40%", label: "don't know where to start" },
];

export default function Home() {
  return (
    <PageTransition>
      <div className="flex flex-1 flex-col">
      <Header />
      <main className="flex-1">
        <section className="relative overflow-hidden border-b border-line">
          <div className="glow-hero absolute inset-0" aria-hidden="true" />
          <div className="bg-grid absolute inset-0" aria-hidden="true" />
          <div className="relative mx-auto w-full max-w-5xl px-4 pb-20 pt-16 sm:px-6 lg:pt-24">
            <p className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs font-semibold text-muted">
              <span className="h-1.5 w-1.5 rounded-full bg-accent shadow-[0_0_8px_rgb(180_255_58_/_0.9)]" />
              Media &amp; Information Literacy · Built with youth
            </p>
            <h1 className="mt-6 max-w-3xl text-5xl font-bold leading-[0.95] tracking-tight text-foreground sm:text-6xl lg:text-7xl">
              Don&apos;t just check the claim.
              <span className="text-shimmer block">Trace the story.</span>
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-muted">
              Drop a screenshot, image or link. See where the media came from,
              how its context changed, and decide what it means — no OSINT
              background required.
            </p>

            <div className="mt-6 inline-flex max-w-full items-center gap-3 rounded-full border border-line bg-surface px-4 py-2">
              <span className="relative flex h-2 w-2 shrink-0">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-accent opacity-75" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-accent" />
              </span>
              <Typewriter />
            </div>

            <div className="mt-10 max-w-2xl">
              <HeroDropzone />
            </div>

            <div className="mt-12 flex flex-wrap items-center gap-x-8 gap-y-3">
              {["Your media", "Your context", "Your judgement"].map((item) => (
                <span
                  key={item}
                  className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-muted"
                >
                  <span className="h-1 w-1 rounded-full bg-accent" />
                  {item}
                </span>
              ))}
            </div>
          </div>
        </section>

        <section
          id="how-it-works"
          className="mx-auto w-full max-w-5xl px-4 py-20 sm:px-6"
        >
          <p className="text-sm font-semibold uppercase tracking-widest text-accent">
            How SourceTrail works
          </p>
          <h2 className="mt-2 max-w-2xl text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            One guided loop. One investigation workspace.
          </h2>
          <p className="mt-3 max-w-xl text-base leading-relaxed text-muted">
            SourceTrail doesn&apos;t tell you what to believe. It gives you the
            trail, shows what changed, and explains what&apos;s actually
            supported — all on one screen.
          </p>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {modules.map((m, i) => (
              <Reveal key={m.step} delay={i * 0.09} className="h-full">
                <SpotlightCard className="h-full p-6">
                  <div className="flex items-center justify-between">
                    <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-accent/10 text-xl">
                      {m.icon}
                    </span>
                    <span className="text-xs font-bold uppercase tracking-wide text-muted">
                      0{i + 1}
                    </span>
                  </div>
                  <p className="mt-5 text-xs font-bold uppercase tracking-widest text-accent">
                    {m.step}
                  </p>
                  <h3 className="mt-1 font-semibold text-foreground">
                    {m.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted">
                    {m.body}
                  </p>
                </SpotlightCard>
              </Reveal>
            ))}
          </div>
        </section>

        <section className="border-t border-line bg-surface/60">
          <div className="mx-auto w-full max-w-5xl px-4 py-20 sm:px-6">
            <p className="text-xs font-semibold uppercase tracking-widest text-accent">
              Backed by research
            </p>
            <h2 className="mt-2 max-w-2xl text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
              A 100-person study with young users shaped every screen.
            </h2>
            <div className="mt-10 grid gap-10 sm:grid-cols-2 lg:grid-cols-4">
              {stats.map((s, i) => (
                <Reveal key={s.value} delay={i * 0.08}>
                  <p className="text-4xl font-bold tracking-tight text-accent">
                    {s.value}
                  </p>
                  <p className="mt-2 text-sm leading-relaxed text-muted">
                    {s.label}
                  </p>
                </Reveal>
              ))}
            </div>
            <Reveal delay={0.1}>
              <div className="mt-12 max-w-2xl rounded-3xl border border-line bg-background/60 p-8">
                <p className="text-xl font-semibold leading-snug text-foreground">
                  SourceTrail doesn&apos;t decide what this means.{" "}
                  <span className="text-accent">You do.</span>
                </p>
                <p className="mt-3 text-sm leading-relaxed text-muted">
                  Your part isn&apos;t to believe or reject. It&apos;s to check
                  before you share — and bring the context back to your
                  community.
                </p>
                <div className="mt-6">
                  <Cta href="/investigate">
                    Start an investigation
                    <span aria-hidden="true">→</span>
                  </Cta>
                </div>
              </div>
            </Reveal>
          </div>
        </section>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-6 sm:px-6">
          <p className="text-xs text-muted">
            SourceTrail · Built with youth · Media &amp; Information Literacy
          </p>
          <p className="text-xs text-muted">
            Don&apos;t just check the claim. Trace the story.
          </p>
        </div>
      </footer>
      </div>
    </PageTransition>
  );
}
