import Header from "@/components/Header";
import Cta from "@/components/ui/Cta";

const modules = [
  {
    step: "TRACE",
    icon: "🧬",
    title: "Find where it came from",
    body: "Discover the original source behind a post — not just the reposts you saw first.",
  },
  {
    step: "CONTEXT",
    icon: "🧩",
    title: "See what changed",
    body: "Compare dates, locations, captions and claims between the original and the viral version.",
  },
  {
    step: "VERIFY",
    icon: "🔎",
    title: "Examine the evidence",
    body: "Primary, supporting and conflicting evidence — organized so you can judge for yourself.",
  },
  {
    step: "LEARN",
    icon: "🧠",
    title: "Build your skills",
    body: "Every investigation teaches the verification technique, so you can do it yourself next time.",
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
    <div className="flex flex-1 flex-col">
      <Header />
      <main className="flex-1">
        <section className="border-b border-stone-200">
          <div className="mx-auto grid w-full max-w-5xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-24">
            <div>
              <p className="inline-flex items-center gap-2 rounded-full border border-orange-200 bg-orange-50 px-3 py-1 text-xs font-semibold text-orange-700">
                <span className="h-1.5 w-1.5 rounded-full bg-orange-500" />
                Media & Information Literacy · Built with youth
              </p>
              <h1 className="mt-5 text-4xl font-bold leading-tight tracking-tight text-stone-900 sm:text-5xl">
                Don’t just check the claim.
                <span className="block text-orange-600">
                  Trace the story.
                </span>
              </h1>
              <p className="mt-5 max-w-lg text-lg leading-relaxed text-stone-600">
                SourceTrail turns fragmented fact-checking into a guided
                investigation. Upload a post, screenshot or link and discover
                where the information came from, how its context changed, and
                how to verify it yourself.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Cta href="/investigate">
                  Start an investigation
                  <span aria-hidden="true">→</span>
                </Cta>
                <a
                  href="#how-it-works"
                  className="inline-flex h-11 items-center rounded-full px-5 text-sm font-semibold text-stone-700 transition-colors hover:bg-stone-100"
                >
                  How it works
                </a>
              </div>
            </div>

            <div className="relative">
              <div className="absolute -inset-4 -z-10 rounded-3xl bg-gradient-to-br from-orange-100 via-amber-50 to-stone-100" />
              <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm">
                <div className="flex items-center gap-2 border-b border-stone-100 pb-3">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-pink-500 to-orange-500 text-xs font-bold text-white">
                    VZ
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-stone-900">
                      vizag_breaking_news
                    </p>
                    <p className="text-xs text-stone-500">
                      Sponsored · 2 hrs ago
                    </p>
                  </div>
                  <span className="ml-auto rounded-full bg-red-50 px-2 py-1 text-[10px] font-bold uppercase tracking-wide text-red-600">
                    🔴 LIVE
                  </span>
                </div>
                <div className="mt-4 aspect-[16/10] rounded-xl bg-gradient-to-br from-stone-200 to-stone-300" />
                <p className="mt-4 text-sm font-medium leading-relaxed text-stone-800">
                  BREAKING: This photograph shows today’s massive earthquake in
                  Vizag! Share this so everyone knows!
                </p>
                <div className="mt-3 flex items-center gap-4 text-xs font-medium text-stone-500">
                  <span>❤️ 24.1K</span>
                  <span>💬 1,204</span>
                  <span>↗ 48.9K</span>
                </div>
                <div className="mt-4 flex items-center gap-2 rounded-xl bg-orange-50 px-3 py-2.5 text-xs text-orange-800">
                  <span className="text-base">⚠️</span>
                  The image is authentic — but it’s from a 2024 earthquake in
                  Japan, not today’s Vizag.
                </div>
              </div>
            </div>
          </div>
        </section>

        <section
          id="how-it-works"
          className="mx-auto w-full max-w-5xl px-4 py-16 sm:px-6"
        >
          <h2 className="text-2xl font-bold tracking-tight text-stone-900">
            How SourceTrail works
          </h2>
          <p className="mt-2 max-w-xl text-stone-600">
            One guided loop. Four steps. No OSINT background required.
          </p>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {modules.map((m, i) => (
              <div
                key={m.step}
                className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-stone-100 text-xl">
                    {m.icon}
                  </span>
                  <span className="text-xs font-bold uppercase tracking-wide text-stone-400">
                    0{i + 1}
                  </span>
                </div>
                <p className="mt-4 text-xs font-bold uppercase tracking-widest text-orange-600">
                  {m.step}
                </p>
                <h3 className="mt-1 font-semibold text-stone-900">{m.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-stone-600">
                  {m.body}
                </p>
              </div>
            ))}
          </div>
        </section>

        <section className="border-t border-stone-200 bg-stone-900 text-white">
          <div className="mx-auto w-full max-w-5xl px-4 py-14 sm:px-6">
            <p className="text-xs font-semibold uppercase tracking-widest text-orange-400">
              Backed by research
            </p>
            <h2 className="mt-2 text-2xl font-bold tracking-tight">
              A 100-person study with young users shaped every screen.
            </h2>
            <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {stats.map((s) => (
                <div key={s.value}>
                  <p className="text-3xl font-bold text-orange-400">
                    {s.value}
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-stone-300">
                    {s.label}
                  </p>
                </div>
              ))}
            </div>
            <div className="mt-10">
              <Cta href="/investigate" variant="secondary">
                Try the demo investigation
                <span aria-hidden="true">→</span>
              </Cta>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
