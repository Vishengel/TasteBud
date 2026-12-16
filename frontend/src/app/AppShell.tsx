import type { ReactNode } from "react";
import { useState } from "react";
import { Outlet } from "react-router";
import { Toaster } from "sonner";
import { BottomBarContext } from "./bottomBar";
import { TabBar } from "./TabBar";

export function AppShell() {
  const [bar, setBar] = useState<ReactNode | null>(null);
  return (
    <BottomBarContext.Provider value={setBar}>
      <div className="min-h-dvh bg-ground text-text">
        {/* Phone leads: one centred column, room left at the bottom for the bar */}
        <main className="mx-auto max-w-[480px] pb-32">
          <Outlet />
        </main>
        {bar ? (
          <div className="fixed inset-x-0 bottom-0 z-20 mx-auto max-w-[480px] px-4 pb-[calc(1.25rem+env(safe-area-inset-bottom))]">{bar}</div>
        ) : (
          <TabBar />
        )}
        <Toaster position="top-center" theme="dark"
          toastOptions={{ style: { background: "#1B3529", color: "#F1F5EF", border: "0", borderRadius: "18px" } }} />
      </div>
    </BottomBarContext.Provider>
  );
}
