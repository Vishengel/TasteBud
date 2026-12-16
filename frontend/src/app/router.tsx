import { createBrowserRouter, Navigate } from "react-router";
import { BlendPage } from "../pages/BlendPage";
import { ConnectPage } from "../pages/ConnectPage";
import { ConnectSuccessPage } from "../pages/ConnectSuccessPage";
import { GigsPage } from "../pages/GigsPage";
import { PlaceholderPage } from "../pages/PlaceholderPage";
import { PlaylistEditorPage } from "../pages/PlaylistEditorPage";
import { PlaylistsPage } from "../pages/PlaylistsPage";
import { SmartPlaylistsPage } from "../pages/SmartPlaylistsPage";
import { TracklistPage } from "../pages/TracklistPage";
import { AppShell } from "./AppShell";

/** Same paths as the NiceGUI app, so bookmarks keep working. */
export const router = createBrowserRouter([
  {
    element: <AppShell />,
    children: [
      { index: true, element: <Navigate to="/event-scanner" replace /> },
      { path: "event-scanner", element: <GigsPage /> },
      { path: "playlist-manager", element: <PlaylistsPage /> },
      { path: "smart-playlists", element: <SmartPlaylistsPage /> },
      { path: "playlist-editor", element: <PlaylistEditorPage /> },
      { path: "tracklist", element: <TracklistPage /> },
      { path: "blend", element: <BlendPage /> },
      { path: "login", element: <ConnectPage /> },
      { path: "login/success", element: <ConnectSuccessPage /> },
      { path: "*", element: <PlaceholderPage title="Page not found" description="Pick a section from the bar below." /> },
    ],
  },
]);
