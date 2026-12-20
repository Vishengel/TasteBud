import { Header } from "../components/Header";
import { MusicNav } from "../components/MusicNav";
import { Notice } from "../components/ui";

/** The tracklist import has no JSON endpoint yet, so this page waits for one. */
export function TracklistPage() {
  return (
    <>
      <Header title="Tracklist" subtitle="Turn a pasted tracklist into a Spotify playlist."><MusicNav /></Header>
      <Notice title="Not here yet">
        This page needs a TasteBud API endpoint that does not exist yet. Until then it lives in the old app.
      </Notice>
    </>
  );
}
