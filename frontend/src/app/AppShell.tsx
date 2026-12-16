import { Outlet } from "react-router";
import { Toaster } from "sonner";
import { TabBar } from "./TabBar";

export function AppShell() {
  return (
    <div className="min-h-dvh bg-ground text-text">
      {/* Phone leads: one centred column, room left at the bottom for the tab bar */}
      <main className="mx-auto max-w-[480px] pb-28">
        <Outlet />
      </main>
      <TabBar />
      <Toaster position="top-center" theme="dark"
        toastOptions={{ style: { background: "#1B3529", color: "#F1F5EF", border: "0", borderRadius: "18px" } }} />
    </div>
  );
}
