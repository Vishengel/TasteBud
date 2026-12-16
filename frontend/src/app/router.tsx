import { createBrowserRouter, Navigate } from "react-router";
import { PlaceholderPage } from "../pages/PlaceholderPage";
import { AppShell } from "./AppShell";

/** Same paths as the NiceGUI app, so bookmarks keep working. */
export const router = createBrowserRouter([
  {
    element: <AppShell />,
    children: [
      { index: true, element: <Navigate to="/event-scanner" replace /> },
      { path: "event-scanner", element: <PlaceholderPage title="Gigs" description="Concerts near you, ranked by what you listen to." /> },
      { path: "playlist-manager", element: <PlaceholderPage title="Playlists" description="Combine your Spotify playlists." /> },
      { path: "smart-playlists", element: <PlaceholderPage title="Smart playlists" description="Playlists that keep themselves up to date." /> },
      { path: "playlist-editor", element: <PlaceholderPage title="Edit playlist" description="Reorder, move and remove tracks in bulk." /> },
      { path: "tracklist", element: <PlaceholderPage title="Tracklist" description="Turn a pasted tracklist into a Spotify playlist." /> },
      { path: "blend", element: <PlaceholderPage title="Blend" description="One playlist from you and your friends." /> },
      { path: "login", element: <PlaceholderPage title="Connect Spotify" description="Link your Spotify account to TasteBud." /> },
      { path: "login/success", element: <PlaceholderPage title="Connected" description="Your Spotify account is linked." /> },
      { path: "*", element: <PlaceholderPage title="Page not found" description="Pick a section from the bar below." /> },
    ],
  },
]);
