import type { Investigation } from "@/lib/types";

export default function SourceIndependence({
  sourceIndependence,
}: {
  sourceIndependence: Investigation["sourceIndependence"];
}) {
  return (
    <div>
      <div className="mx-auto w-full max-w-sm">
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-center">
          <p className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
            Original source
          </p>
          <p className="mt-0.5 text-sm font-semibold text-stone-900">
            Kyodo News article · Jan 2024
          </p>
        </div>
        <div className="mx-auto h-6 w-0.5 bg-stone-300" />
        <div className="flex items-center gap-1">
          <span className="h-0.5 flex-1 bg-stone-300" />
          <span className="rounded-full bg-stone-900 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-white">
            reposts
          </span>
          <span className="h-0.5 flex-1 bg-stone-300" />
        </div>
      </div>
      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {sourceIndependence.posts
          .filter((p) => p.name !== "Kyodo News article")
          .map((post) => (
            <div
              key={post.name}
              className="rounded-xl border border-stone-200 bg-white px-4 py-3 text-center"
            >
              <p className="text-sm font-semibold text-stone-900">{post.name}</p>
              <p className="mt-0.5 text-xs text-stone-500">{post.note}</p>
            </div>
          ))}
      </div>
      <div className="mx-auto mt-4 w-full max-w-sm">
        <div className="mx-auto h-6 w-0.5 bg-stone-300" />
        <div className="rounded-xl border border-orange-200 bg-orange-50 px-4 py-3 text-center">
          <p className="text-[10px] font-bold uppercase tracking-widest text-orange-700">
            Viral claim
          </p>
          <p className="mt-0.5 text-sm font-semibold text-stone-900">
            You saw this · Aug 2026
          </p>
        </div>
      </div>
    </div>
  );
}
