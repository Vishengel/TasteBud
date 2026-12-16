import { useState } from "react";
import { useSearchParams } from "react-router";
import { spotifyAuth } from "../api/endpoints";
import { Header } from "../components/Header";
import { Button, TextField } from "../components/ui";
import { errorMessage } from "../lib/format";
import { getUserId } from "../lib/user";

const ERRORS: Record<string, { text: string; tone: "error" | "info" }> = {
  auth_failed: { text: "Spotify did not approve the connection. Try again.", tone: "error" },
  wrong_account: {
    text: "You approved a different Spotify account than the user ID you entered. Check your user ID and try again.",
    tone: "error",
  },
  cancelled: { text: "You cancelled the Spotify login.", tone: "info" },
};

export function ConnectPage() {
  const [params] = useSearchParams();
  const known = ERRORS[params.get("error") ?? ""];
  const [userId, setUserIdDraft] = useState(getUserId);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  const connect = async () => {
    setBusy(true);
    setFailure(null);
    try {
      // Spotify sends people back to /login/success, which remembers the ID on this device
      window.location.assign(await spotifyAuth.authorizeUrl(userId.trim()));
    } catch (error) {
      setFailure(errorMessage(error));
      setBusy(false);
    }
  };

  return (
    <>
      <Header title="Connect Spotify"
        subtitle="TasteBud reads your top tracks and makes playlists for you. You do this once; Spotify asks you to approve it." />
      <form className="flex flex-col gap-4 px-5 pt-6" onSubmit={(e) => { e.preventDefault(); if (userId.trim()) connect(); }}>
        {known && (
          <p role={known.tone === "error" ? "alert" : "status"}
            className={`m-0 text-body ${known.tone === "error" ? "font-semibold text-accent" : "text-text-muted"}`}>
            {known.text}
          </p>
        )}
        {failure && <p role="alert" className="m-0 text-body font-semibold text-accent">{failure}</p>}
        <TextField label="Spotify user ID" value={userId} onChange={(e) => setUserIdDraft(e.target.value)} autoComplete="username"
          hint="It is under Spotify, Account, Edit profile." />
        <Button type="submit" disabled={busy || !userId.trim()}>{busy ? "Opening Spotify…" : "Connect with Spotify"}</Button>
      </form>
    </>
  );
}
