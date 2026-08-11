import Logo from "./Logo";
import StepNav from "./StepNav";

export default function Header({ step }: { step?: string }) {
  return (
    <header className="sticky top-0 z-20 border-b border-stone-200/80 bg-[var(--color-background)]/85 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
        <Logo />
        {step ? <StepNav activeKey={step} /> : null}
      </div>
    </header>
  );
}
