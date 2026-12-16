import type { ReactNode } from "react";
import { useState } from "react";
import { Link } from "react-router";
import { setUserId, useUserId } from "../lib/user";
import { Button, TextField } from "./ui";

/** Pages that read Spotify need a user id. Without one remembered, ask for it here or send people to Connect. */
export function UserGate({ children }: { children: (userId: string) => ReactNode }) {
  const userId = useUserId();
  const [draft, setDraft] = useState("");
  if (userId) return <>{children(userId)}</>;
  return (
    <form className="flex flex-col gap-4 px-5 py-6"
      onSubmit={(event) => {
        event.preventDefault();
        if (draft.trim()) setUserId(draft.trim());
      }}>
      <h2 className="m-0 text-section font-bold">Which Spotify account?</h2>
      <TextField label="Spotify user ID" value={draft} onChange={(e) => setDraft(e.target.value)}
        autoComplete="username" hint="It is under Spotify, Account, Edit profile." />
      <Button type="submit" disabled={!draft.trim()}>Continue</Button>
      <p className="m-0 text-secondary text-text-muted">
        Not connected yet? <Link to="/login" className="font-semibold text-accent">Connect Spotify</Link> first.
      </p>
    </form>
  );
}
