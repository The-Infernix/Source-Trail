import { STEPS, getStepIndex } from "@/lib/steps";

export default function StepNav({ activeKey }: { activeKey: string }) {
  const active = getStepIndex(activeKey);

  return (
    <nav
      aria-label="Investigation progress"
      className="hidden items-center gap-1 md:flex"
    >
      {STEPS.map((step, i) => {
        const isDone = i < active;
        const isCurrent = i === active;
        return (
          <div key={step.key} className="flex items-center">
            {i > 0 && (
              <span
                className={`mx-1 h-px w-4 ${
                  isDone || isCurrent ? "bg-orange-500" : "bg-stone-300"
                }`}
              />
            )}
            <span
              className={`flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${
                isCurrent
                  ? "bg-orange-600 text-white"
                  : isDone
                    ? "text-orange-700"
                    : "text-stone-400"
              }`}
            >
              <span
                className={`flex h-4 w-4 items-center justify-center rounded-full text-[10px] ${
                  isCurrent
                    ? "bg-white/20"
                    : isDone
                      ? "bg-orange-100"
                      : "bg-stone-100"
                }`}
              >
                {isDone ? "✓" : i + 1}
              </span>
              {step.label}
            </span>
          </div>
        );
      })}
    </nav>
  );
}
