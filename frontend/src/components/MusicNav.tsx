import { NavLink } from "react-router";

const LINKS = [
  { to: "/playlist-manager", label: "Playlists" },
  { to: "/smart-playlists", label: "Smart" },
  { to: "/playlist-editor", label: "Edit" },
  { to: "/tracklist", label: "Tracklist" },
];

/** The Music tab holds four pages; this row switches between them inside the sleeve header. */
export function MusicNav() {
  return (
    <nav aria-label="Music" className="-mx-5 overflow-x-auto px-5">
      <ul className="flex gap-2">
        {LINKS.map((link) => (
          <li key={link.to}>
            <NavLink to={link.to}
              className={({ isActive }) =>
                `flex h-11 items-center rounded-full px-4 text-secondary font-semibold no-underline ${
                  isActive ? "bg-text text-ground" : "bg-ground/35 text-text"
                }`}>
              {link.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}
