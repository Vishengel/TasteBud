import type { ReactNode } from "react";
import { useRef } from "react";

/** A plain list row on the ground: art, two lines of text and trailing controls. No card around it. */
export function Row({ leading, title, subtitle, trailing, selected, onClick, onLongPress, highlight }: {
  leading?: ReactNode;
  title: ReactNode;
  subtitle?: ReactNode;
  trailing?: ReactNode;
  selected?: boolean;
  highlight?: boolean;
  onClick?: () => void;
  onLongPress?: () => void;
}) {
  // Refs, not locals: the row re-renders mid-press once a long press picks it
  const timer = useRef<number | undefined>(undefined);
  const start = useRef<{ x: number; y: number } | null>(null);
  const firedLongPress = useRef(false);
  const cancel = () => {
    window.clearTimeout(timer.current);
    timer.current = undefined;
  };
  const pressProps = onLongPress
    ? {
        onPointerDown: (event: React.PointerEvent) => {
          if (event.button !== 0) return;
          firedLongPress.current = false;
          start.current = { x: event.clientX, y: event.clientY };
          cancel();
          timer.current = window.setTimeout(() => {
            timer.current = undefined;
            firedLongPress.current = true;
            onLongPress();
          }, 450);
        },
        onPointerMove: (event: React.PointerEvent) => {
          // Scrolling the list is not a long press
          if (start.current && Math.hypot(event.clientX - start.current.x, event.clientY - start.current.y) > 10) cancel();
        },
        onPointerUp: cancel,
        onPointerLeave: cancel,
        onPointerCancel: cancel,
        onContextMenu: (event: React.MouseEvent) => {
          event.preventDefault();
          cancel();
          if (firedLongPress.current) return;
          firedLongPress.current = true;
          onLongPress();
        },
      }
    : {};
  const handleClick = () => {
    // The click that ends a long press must not toggle the row straight back
    if (firedLongPress.current) {
      firedLongPress.current = false;
      return;
    }
    onClick?.();
  };
  const body = (
    <>
      {leading}
      <span className="flex min-w-0 flex-1 flex-col">
        <span className={`truncate text-track font-semibold ${highlight ? "text-accent" : ""}`}>{title}</span>
        {subtitle && (
          <span className={`text-secondary text-text-muted ${typeof subtitle === "string" ? "truncate" : "min-w-0"}`}>{subtitle}</span>
        )}
      </span>
    </>
  );
  return (
    <li className={`flex min-h-15 items-center gap-3.5 rounded-row px-2.5 py-1.5 select-none ${selected ? "bg-raised-selected" : ""}`}>
      {onClick ? (
        <button type="button" onClick={handleClick} {...pressProps}
          className="flex min-w-0 flex-1 items-center gap-3.5 py-1 text-left">
          {body}
        </button>
      ) : (
        <span className="flex min-w-0 flex-1 items-center gap-3.5 py-1">{body}</span>
      )}
      {trailing}
    </li>
  );
}
