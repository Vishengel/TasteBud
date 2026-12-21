import { useEffect } from "react";
import { Link, useSearchParams } from "react-router";
import { spotifyAuth } from "../api/endpoints";
import { Header } from "../components/Header";
import { Notice } from "../components/ui";
import { useLoad } from "../lib/useLoad";
import { setUserId } from "../lib/user";

export function ConnectSuccessPage() {
  const [params] = useSearchParams();
  const userId = params.get("user_id") ?? "";
  const profile = useLoad(userId ? () => spotifyAuth.profile(userId) : null, userId);

  useEffect(() => {
    if (userId) setUserId(userId);
  }, [userId]);

  if (!userId) {
    return (
      <>
        <Header title="Connect Spotify" />
        <Notice title="Nothing to confirm" action={<Link to="/login" className="inline-flex min-h-11 items-center font-semibold text-accent">Connect Spotify</Link>}>
          This page opens after Spotify approves the connection.
        </Notice>
      </>
    );
  }

  const name = profile.state.status === "ready" ? profile.state.data.display_name || userId : userId;
  return (
    <>
      <Header title="You're connected" subtitle={`Spotify account ${name} is linked to TasteBud.`} />
      <div className="flex flex-col gap-4 px-5 pt-6">
        <p className="m-0 text-body text-text-muted">
          Tell whoever makes the blend your Spotify user ID, <span className="font-semibold text-text">{userId}</span>, then they can add you.
        </p>
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          <Link to="/blend" className="inline-flex min-h-11 items-center font-semibold text-accent">Make a blend</Link>
          <Link to="/playlist-manager" className="inline-flex min-h-11 items-center font-semibold text-accent">See your playlists</Link>
        </div>
      </div>
    </>
  );
}
