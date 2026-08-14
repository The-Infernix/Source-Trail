import Logo from "./Logo";
import MomentNav from "./MomentNav";

export default function Header({ step }: { step?: string }) {
  void step;
  return (
    <header
      style={{ viewTransitionName: "site-header" }}
      className="sticky top-0 z-20 border-b border-line bg-background/85 backdrop-blur"
    >
      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
        <Logo />
        <MomentNav />
      </div>
    </header>
  );
}
