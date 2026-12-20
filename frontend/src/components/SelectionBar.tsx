import type { ReactNode } from "react";

/** The bar that replaces the tab bar while tracks are picked. */
export function SelectionBar({ count, children }: { count: number; children: ReactNode }) {
  return (
    <div className="flex h-16 items-center gap-1 rounded-full bg-text pr-1.5 pl-4 text-ground shadow-float">
      <span className="flex-1 font-bold whitespace-nowrap">{count} picked</span>
      {children}
    </div>
  );
}

export function SelectionAction({ children, onClick, strong, disabled }: {
  children: ReactNode;
  onClick: () => void;
  strong?: boolean;
  disabled?: boolean;
}) {
  return (
    <button type="button" onClick={onClick} disabled={disabled}
      className={`h-11 rounded-full px-2.5 font-semibold whitespace-nowrap disabled:opacity-40 ${strong ? "bg-ground px-4 text-text" : "text-ground"}`}>
      {children}
    </button>
  );
}
