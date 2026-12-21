import type { ReactNode } from "react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { BackIcon } from "./icons";
import { RoundButton } from "./ui";

/**
 * The sleeve-coloured header from DESIGN.md. Once it scrolls out of view a compact bar
 * with the same title and actions sticks to the top; scrolling back up shows the full header again.
 */
export function Header({ title, subtitle, art, back, actions, children }: {
  title: string;
  subtitle?: ReactNode;
  art?: ReactNode;
  back?: string;
  actions?: ReactNode;
  children?: ReactNode;
}) {
  const navigate = useNavigate();
  const ref = useRef<HTMLElement>(null);
  const [compact, setCompact] = useState(false);

  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const observer = new IntersectionObserver(([entry]) => setCompact(!entry.isIntersecting), {
      rootMargin: "-72px 0px 0px 0px",
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const backButton = back && (
    <RoundButton label="Back" onClick={() => navigate(back)} className="bg-ground/35 text-text"><BackIcon /></RoundButton>
  );

  return (
    <>
      <div aria-hidden={!compact}
        className={`fixed inset-x-0 top-0 z-30 mx-auto flex max-w-[480px] items-center gap-2.5 rounded-b-[22px] bg-sleeve py-2.5 pr-3 pl-2.5 shadow-float transition-transform duration-200 ${
          compact ? "translate-y-0" : "pointer-events-none -translate-y-full"
        }`}>
        {backButton || <span className="w-2" />}
        <span className="min-w-0 flex-1 truncate text-title-compact font-[750]">{title}</span>
        {actions}
      </div>
      <header ref={ref} className="rounded-b-sheet bg-sleeve px-5 pt-3.5 pb-5 [&_.field-label]:text-[#D3E2D9]">
        <div className="-mx-2.5 flex h-11 items-center justify-between">{backButton}</div>
        <div className="mt-2 flex items-end gap-4">
          {art}
          <div className="min-w-0 flex-1">
            <h1 className="m-0 text-title font-[750] [font-variation-settings:'opsz'_96]">{title}</h1>
            {subtitle && <p className="mt-2 mb-0 text-secondary text-[#D3E2D9]">{subtitle}</p>}
          </div>
        </div>
        {(children || actions) && (
          <div className="mt-4 flex flex-col gap-3">
            {children}
            {actions && <div className="flex items-center justify-end gap-2.5">{actions}</div>}
          </div>
        )}
      </header>
    </>
  );
}
