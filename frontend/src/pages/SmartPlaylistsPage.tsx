import { useState } from "react";
import { Link } from "react-router";
import { toast } from "sonner";
import { smartPlaylists as smartApi } from "../api/endpoints";
import type { SmartPlaylist, SmartPlaylistDraft, TrackSource } from "../api/types";
import { Cover } from "../components/Cover";
import { Header } from "../components/Header";
import { CloseIcon, ExternalIcon, PlusIcon, SyncIcon } from "../components/icons";
import { MusicNav } from "../components/MusicNav";
import { Row } from "../components/Row";
import { Sheet, SheetAction } from "../components/Sheet";
import { Button, Notice, RoundButton, Select, TextField, Toggle } from "../components/ui";
import { UserGate } from "../components/UserGate";
import { UserLine } from "../components/UserLine";
import { errorMessage, formatTimeAgo, plural } from "../lib/format";
import { useLoad } from "../lib/useLoad";
import { useUserId } from "../lib/user";

const sourceKey = (source: TrackSource) => `${source.kind}:${source.playlist_id ?? source.period ?? ""}`;
const spotifyUrl = (playlistId: string) => `https://open.spotify.com/playlist/${playlistId}`;

function describeRules(smart: SmartPlaylist) {
  const parts = [smart.rules.deduplicate ? "no duplicates" : "duplicates kept"];
  if (smart.rules.max_n_tracks) parts.push(`at most ${smart.rules.max_n_tracks}`);
  return parts.join(", ");
}

function describeSync(smart: SmartPlaylist) {
  if (!smart.last_synced_at) return "Not synced yet";
  if (smart.last_sync_error) return `Sync failed ${formatTimeAgo(smart.last_synced_at)}`;
  return `${plural(smart.n_tracks ?? 0, "track")}, synced ${formatTimeAgo(smart.last_synced_at)}`;
}

export function SmartPlaylistsPage() {
  const userId = useUserId();
  if (userId) return <SmartPlaylists userId={userId} />;
  return (
    <>
      <Header title="Smart playlists" subtitle="Playlists that keep themselves up to date."><MusicNav /></Header>
      <UserGate>{() => null}</UserGate>
    </>
  );
}

function SmartPlaylists({ userId }: { userId: string }) {
  const { state, reload, set } = useLoad(() => smartApi.list(userId), userId);
  const [editing, setEditing] = useState<SmartPlaylist | "new" | null>(null);
  const [open, setOpen] = useState<SmartPlaylist | null>(null);
  const [deleting, setDeleting] = useState<SmartPlaylist | null>(null);
  const [syncing, setSyncing] = useState<number[]>([]);

  const replace = (smart: SmartPlaylist) => {
    if (state.status !== "ready") return;
    const exists = state.data.some((s) => s.id === smart.id);
    set(exists ? state.data.map((s) => (s.id === smart.id ? smart : s)) : [...state.data, smart]);
  };

  const sync = async (smart: SmartPlaylist) => {
    setSyncing((ids) => [...ids, smart.id]);
    try {
      const synced = await smartApi.sync(userId, smart.id);
      replace(synced);
      if (synced.last_sync_error) toast.error(`Sync failed: ${synced.last_sync_error}`);
      else toast.success(`Synced ${synced.name}: ${plural(synced.n_tracks ?? 0, "track")}`);
    } catch (error) {
      toast.error(`Sync failed: ${errorMessage(error)}`);
    } finally {
      setSyncing((ids) => ids.filter((id) => id !== smart.id));
    }
  };

  const remove = async (smart: SmartPlaylist) => {
    setDeleting(null);
    try {
      await smartApi.remove(userId, smart.id);
      if (state.status === "ready") set(state.data.filter((s) => s.id !== smart.id));
      toast(`Deleted ${smart.name}. Its Spotify playlist stays, but no longer updates.`);
    } catch (error) {
      toast.error(errorMessage(error));
    }
  };

  return (
    <>
      <Header title="Smart playlists" subtitle={<UserLine userId={userId} />}
        actions={<Button onClick={() => setEditing("new")} className="h-11"><PlusIcon /> New</Button>}>
        <MusicNav />
      </Header>
      {state.status === "loading" && <Notice tone="busy" title="Loading smart playlists" />}
      {state.status === "error" && (
        <Notice tone="error" title="Could not load smart playlists" action={<Button variant="quiet" onClick={reload}>Try again</Button>}>
          {state.error}
        </Notice>
      )}
      {state.status === "ready" && state.data.length === 0 && (
        <Notice title="No smart playlists yet" action={<Button onClick={() => setEditing("new")}>Make your first</Button>}>
          Mix playlists, your saved tracks and your top tracks into one playlist. TasteBud refreshes it every few hours.
        </Notice>
      )}
      {state.status === "ready" && state.data.length > 0 && (
        <ul className="m-0 flex list-none flex-col px-2.5 pt-4">
          {state.data.map((smart) => (
            <Row key={smart.id}
              leading={<Cover seed={smart.name} />}
              title={smart.name}
              onClick={() => setOpen(smart)}
              subtitle={
                <>
                  <span className="block truncate">{smart.sources.map((s) => s.label).join(" + ")}</span>
                  <span className={`block truncate ${smart.last_sync_error ? "text-accent" : ""}`}>{describeSync(smart)}</span>
                </>
              }
              trailing={
                <RoundButton label={`Sync ${smart.name} now`} onClick={() => sync(smart)} disabled={syncing.includes(smart.id)}
                  className="bg-raised-strong text-text">
                  <span className={syncing.includes(smart.id) ? "animate-spin" : ""}><SyncIcon /></span>
                </RoundButton>
              }
            />
          ))}
        </ul>
      )}

      <Sheet open={open !== null} onOpenChange={(next) => !next && setOpen(null)} title={open?.name ?? ""}>
        {open && (
          <>
            <p className="m-0 px-3 pb-2 text-secondary text-text-muted">
              {open.sources.map((s) => s.label).join(" + ")}. {describeRules(open)}.
            </p>
            {open.last_sync_error && <p className="m-0 px-3 pb-2 text-secondary text-accent">{open.last_sync_error}</p>}
            <SheetAction onClick={() => { setEditing(open); setOpen(null); }}>Change recipe</SheetAction>
            {open.target_playlist_id && (
              <>
                <a href={spotifyUrl(open.target_playlist_id)} target="_blank" rel="noreferrer"
                  className="flex min-h-13 items-center gap-3 rounded-row px-3 text-track font-semibold text-text no-underline hover:bg-raised-strong">
                  <ExternalIcon /> Open in Spotify
                </a>
                <Link to={`/playlist-editor?playlist=${encodeURIComponent(open.target_playlist_id)}`}
                  className="flex min-h-13 items-center gap-3 rounded-row px-3 text-track font-semibold text-text no-underline hover:bg-raised-strong">
                  See the tracks
                </Link>
              </>
            )}
            <SheetAction tone="danger" onClick={() => { setDeleting(open); setOpen(null); }}>Delete</SheetAction>
          </>
        )}
      </Sheet>

      <Sheet open={deleting !== null} onOpenChange={(next) => !next && setDeleting(null)} title={`Delete ${deleting?.name ?? ""}?`}>
        <p className="m-0 px-2 pb-4 text-body text-text-muted">The Spotify playlist stays, but stops updating.</p>
        <div className="flex gap-2.5 px-2">
          <Button variant="quiet" className="flex-1" onClick={() => setDeleting(null)}>Keep it</Button>
          <Button className="flex-1" onClick={() => deleting && remove(deleting)}>Delete</Button>
        </div>
      </Sheet>

      {editing !== null && (
        <EditorSheet userId={userId} smart={editing === "new" ? null : editing} onClose={() => setEditing(null)}
          onSaved={(saved) => { replace(saved); setEditing(null); sync(saved); }} />
      )}
    </>
  );
}

function EditorSheet({ userId, smart, onClose, onSaved }: {
  userId: string;
  smart: SmartPlaylist | null;
  onClose: () => void;
  onSaved: (smart: SmartPlaylist) => void;
}) {
  const options = useLoad(() => smartApi.sources(userId), userId);
  const [name, setName] = useState(smart?.name ?? "");
  const [sources, setSources] = useState<TrackSource[]>(smart?.sources ?? []);
  const [deduplicate, setDeduplicate] = useState(smart?.rules.deduplicate ?? true);
  const [maxTracks, setMaxTracks] = useState(smart?.rules.max_n_tracks ? String(smart.rules.max_n_tracks) : "");
  const [busy, setBusy] = useState(false);

  const chosen = new Set(sources.map(sourceKey));
  const available = options.state.status === "ready" ? options.state.data.filter((s) => !chosen.has(sourceKey(s))) : [];
  const maxN = maxTracks.trim() ? Number(maxTracks) : null;
  const valid = name.trim() !== "" && sources.length > 0 && (maxN === null || (Number.isInteger(maxN) && maxN > 0));

  const save = async () => {
    const draft: SmartPlaylistDraft = { name: name.trim(), sources, rules: { deduplicate, max_n_tracks: maxN } };
    setBusy(true);
    try {
      onSaved(smart ? await smartApi.update(userId, smart.id, draft) : await smartApi.create(userId, draft));
    } catch (error) {
      toast.error(errorMessage(error));
      setBusy(false);
    }
  };

  return (
    <Sheet open onOpenChange={(next) => !next && onClose()} title={smart ? "Change recipe" : "New smart playlist"}>
      <form className="flex flex-col gap-4 px-2 pb-2" onSubmit={(e) => { e.preventDefault(); if (valid) save(); }}>
        <TextField label="Name" value={name} onChange={(e) => setName(e.target.value)} />
        <div className="flex flex-col gap-1.5">
          <span className="text-secondary font-semibold text-text-muted">Sources, merged in this order</span>
          {sources.length === 0 && <p className="m-0 text-secondary text-text-muted">Add at least one.</p>}
          <ol className="m-0 flex list-none flex-col gap-1.5 p-0">
            {sources.map((source, index) => (
              <li key={sourceKey(source)} className="flex min-h-12 items-center gap-3 rounded-row bg-raised-strong pl-4">
                <span className="text-secondary font-bold text-accent">{index + 1}</span>
                <span className="min-w-0 flex-1 truncate text-body">{source.label}</span>
                <RoundButton label={`Remove ${source.label}`} onClick={() => setSources(sources.filter((_, i) => i !== index))}
                  className="text-text-muted"><CloseIcon /></RoundButton>
              </li>
            ))}
          </ol>
          {options.state.status === "loading" && <p className="m-0 text-secondary text-text-muted">Loading your playlists…</p>}
          {options.state.status === "error" && <p className="m-0 text-secondary text-accent">{options.state.error}</p>}
          {available.length > 0 && (
            <Select label="Add a source" value={null} placeholder="Pick a playlist or list"
              options={available.map((s) => ({ value: sourceKey(s), label: s.label }))}
              onChange={(key) => {
                const source = available.find((s) => sourceKey(s) === key);
                if (source) setSources([...sources, source]);
              }} />
          )}
        </div>
        <Toggle label="Remove duplicates" checked={deduplicate} onChange={setDeduplicate} />
        <TextField label="Maximum tracks" inputMode="numeric" value={maxTracks} placeholder="No maximum"
          onChange={(e) => setMaxTracks(e.target.value.replace(/\D/g, ""))}
          hint="Earlier sources win when it gets full." />
        <p className="m-0 text-secondary text-text-muted">
          TasteBud overwrites the Spotify playlist every few hours, so edits there get lost.
        </p>
        <Button type="submit" disabled={!valid || busy}>{busy ? "Saving…" : "Save and sync"}</Button>
      </form>
    </Sheet>
  );
}
