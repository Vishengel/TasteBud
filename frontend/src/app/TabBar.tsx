import type { ReactNode } from "react";
import { NavLink, useLocation } from "react-router";

type Tab = { label: string; to: string; matches: string[]; icon: ReactNode };

const icon = (path: ReactNode) => (
  <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    {path}
  </svg>
);

/** The four groups from DESIGN.md. A tab is active on every page of its group. */
export const TABS: Tab[] = [
  {
    label: "Music",
    to: "/playlist-manager",
    matches: ["/playlist-manager", "/smart-playlists", "/playlist-editor", "/tracklist"],
    icon: icon(<><path d="M9 18V5l11-2v13" /><circle cx="6" cy="18" r="3" /><circle cx="17" cy="16" r="3" /></>),
  },
  {
    label: "Taste",
    to: "/blend",
    matches: ["/blend"],
    icon: icon(<path d="M4 20V10M10 20V4M16 20v-7M21 20H3" />),
  },
  {
    label: "Gigs",
    to: "/event-scanner",
    matches: ["/event-scanner"],
    icon: icon(<><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" /></>),
  },
  {
    label: "Friends",
    to: "/login",
    matches: ["/login"],
    icon: icon(<><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20c.8-3.5 3.4-5.5 6.5-5.5s5.7 2 6.5 5.5M16 4.5a3.5 3.5 0 0 1 0 7M18 14.5c2 .6 3.2 2.5 3.5 5.5" /></>),
  },
];

export function isTabActive(tab: Tab, pathname: string): boolean {
  return tab.matches.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));
}

export function TabBar() {
  const { pathname } = useLocation();
  return (
    <nav aria-label="Main"
      className="fixed inset-x-0 bottom-0 z-20 bg-ground pb-[env(safe-area-inset-bottom)]">
      <ul className="mx-auto grid max-w-[480px] grid-cols-4 px-2 pt-1">
        {TABS.map((tab) => {
          const active = isTabActive(tab, pathname);
          return (
            <li key={tab.label}>
              <NavLink to={tab.to} aria-current={active ? "page" : undefined}
                className={`flex h-14 flex-col items-center justify-center gap-0.5 rounded-row text-tab no-underline ${
                  active ? "font-bold text-text" : "font-medium text-text-muted"
                }`}>
                {tab.icon}
                {tab.label}
              </NavLink>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
