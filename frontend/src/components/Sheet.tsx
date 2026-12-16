import { Dialog } from "@base-ui/react/dialog";
import type { ReactNode } from "react";

/** A bottom sheet over a dimmed screen, for track options and short forms. */
export function Sheet({ open, onOpenChange, title, children }: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  children: ReactNode;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 z-40 bg-[rgb(5_12_9/0.62)] transition-opacity data-[ending-style]:opacity-0 data-[starting-style]:opacity-0" />
        <Dialog.Popup
          className="[&_.field]:bg-ground/55 fixed inset-x-0 bottom-0 z-50 mx-auto max-h-[85dvh] max-w-[480px] overflow-y-auto rounded-t-sheet bg-raised px-4 pt-2.5 pb-[calc(1.5rem+env(safe-area-inset-bottom))] text-text shadow-sheet transition-transform duration-300 ease-sheet data-[ending-style]:translate-y-full data-[starting-style]:translate-y-full">
          <div aria-hidden="true" className="mx-auto mb-3 h-1.5 w-10 rounded-full bg-raised-strong" />
          <Dialog.Title className="m-0 px-2 pb-2 text-section font-bold">{title}</Dialog.Title>
          {children}
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function SheetAction({ children, onClick, tone }: { children: ReactNode; onClick: () => void; tone?: "danger" }) {
  return (
    <button type="button" onClick={onClick}
      className={`flex min-h-13 w-full items-center gap-3 rounded-row px-3 text-left text-track font-semibold hover:bg-raised-strong ${
        tone === "danger" ? "text-accent" : "text-text"
      }`}>
      {children}
    </button>
  );
}
