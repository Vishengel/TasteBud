import { useMemo, useState } from "react";
import { Link } from "react-router";
import { toast } from "sonner";
import { playlists as playlistsApi } from "../api/endpoints";
import type { Playlist } from "../api/types";
import { useBottomBar } from "../app/bottomBar";
import { Cover } from "../components/Cover";
import { Header } from "../components/Header";
import { CloseIcon, ExternalIcon, MoreIcon } from "../components/icons";
import { MusicNav } from "../components/MusicNav";
import { Row } from "../components/Row";
import { SelectionAction, SelectionBar } from "../components/SelectionBar";
import { Sheet, SheetAction } from "../components/Sheet";
import { Button, Notice, RoundButton, SectionHeading, TextField } from "../components/ui";
import { UserGate } from "../components/UserGate";
import { UserLine } from "../components/UserLine";
import { errorMessage, plural } from "../lib/format";
import { useLoad } from "../lib/useLoad";
import { useUserId } from "../lib/user";

export function PlaylistsPage() {
  const userId = useUserId();
  return (
    <>
      <Header title="Playlists" subtitle={userId ? <UserLine userId={userId} /> : "Combine your Spotify playlists."}>
        <MusicNav />
      </Header>
      <UserGate>{(id) => <PlaylistList userId={id} />}</UserGate>
    </>
  );
}

function PlaylistList({ userId }: { userId: string }) {
  const { state, reload } = useLoad(() => playlistsApi.list(userId), userId);
  const [picked, setPicked] = useState<string[]>([]);
  const [openPlaylist, setOpenPlaylist] = useState<Playlist | null>(null);
  const [combineOpen, setCombineOpen] = useState(false);

  const toggle = (id: string) => setPicked((ids) => (ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id]));

  const bar = useMemo(
    () =>
      picked.length > 0 ? (
        <SelectionBar count={picked.length}>
          <SelectionAction onClick={() => setPicked([])}>Clear</SelectionAction>
          <SelectionAction strong disabled={picked.length < 2} onClick={() => setCombineOpen(true)}>Combine</SelectionAction>
        </SelectionBar>
      ) : null,
    [picked.length],
  );
  useBottomBar(bar);

  if (state.status === "loading") return <Notice tone="busy" title="Loading your playlists" />;
  if (state.status === "error") {
    return (
      <Notice tone="error" title="Could not load your playlists" action={<Button variant="quiet" onClick={reload}>Try again</Button>}>
        {state.error}
      </Notice>
    );
  }

  // Spotify lists followed playlists too; TasteBud only edits and combines your own
  const own = state.data.filter((p) => p.owner_id === userId && !p.generated_by_tastebud);
  const made = state.data.filter((p) => p.generated_by_tastebud);
  const selecting = picked.length > 0;

  const playlistRow = (playlist: Playlist, pickable: boolean) => (
    <Row key={playlist.id}
      leading={<Cover seed={playlist.name} />}
      title={playlist.name}
      subtitle={plural(playlist.n_tracks, "track")}
      selected={picked.includes(playlist.id)}
      onClick={() => (selecting && pickable ? toggle(playlist.id) : setOpenPlaylist(playlist))}
      onLongPress={pickable ? () => toggle(playlist.id) : undefined}
      trailing={
        picked.includes(playlist.id) ? (
          <RoundButton label={`Unpick ${playlist.name}`} onClick={() => toggle(playlist.id)} className="text-accent"><CloseIcon /></RoundButton>
        ) : (
          <RoundButton label={`Options for ${playlist.name}`} onClick={() => setOpenPlaylist(playlist)} className="text-text-muted"><MoreIcon /></RoundButton>
        )
      }
    />
  );

  return (
    <>
      <SectionHeading aside={<span className="text-secondary text-text-muted">{plural(own.length, "playlist")}</span>}>Yours</SectionHeading>
      {own.length === 0 ? (
        <Notice title="No playlists of your own yet">Make one in Spotify, then come back here.</Notice>
      ) : (
        <>
          <p className="m-0 px-5 pb-2 text-secondary text-text-muted">Hold a playlist to pick it, then combine two or more into one.</p>
          <ul className="m-0 flex list-none flex-col px-2.5">{own.map((p) => playlistRow(p, true))}</ul>
        </>
      )}
      <SectionHeading>Made by TasteBud</SectionHeading>
      {made.length === 0 ? (
        <p className="m-0 px-5 text-secondary text-text-muted">Combined, blended and smart playlists show up here.</p>
      ) : (
        <ul className="m-0 flex list-none flex-col px-2.5">{made.map((p) => playlistRow(p, false))}</ul>
      )}

      <Sheet open={openPlaylist !== null} onOpenChange={(open) => !open && setOpenPlaylist(null)} title={openPlaylist?.name ?? ""}>
        {openPlaylist && (
          <>
            <Link to={`/playlist-editor?playlist=${encodeURIComponent(openPlaylist.id)}`}
              className="flex min-h-13 items-center gap-3 rounded-row px-3 text-track font-semibold text-text no-underline hover:bg-raised-strong">
              Edit tracks
            </Link>
            {!openPlaylist.generated_by_tastebud && (
              <SheetAction onClick={() => { toggle(openPlaylist.id); setOpenPlaylist(null); }}>
                {picked.includes(openPlaylist.id) ? "Unpick" : "Pick for combining"}
              </SheetAction>
            )}
            <a href={openPlaylist.external_url} target="_blank" rel="noreferrer"
              className="flex min-h-13 items-center gap-3 rounded-row px-3 text-track font-semibold text-text no-underline hover:bg-raised-strong">
              <ExternalIcon /> Open in Spotify
            </a>
          </>
        )}
      </Sheet>
      <CombineSheet open={combineOpen} onOpenChange={setCombineOpen} userId={userId} playlistIds={picked}
        onCombined={() => { setPicked([]); reload(); }} />
    </>
  );
}

function CombineSheet({ open, onOpenChange, userId, playlistIds, onCombined }: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  userId: string;
  playlistIds: string[];
  onCombined: () => void;
}) {
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);

  const combine = async () => {
    setBusy(true);
    try {
      const combined = await playlistsApi.combine(userId, playlistIds, name.trim() || null);
      toast.success(`Made ${combined.name} with ${plural(combined.n_tracks, "track")}`, {
        action: { label: "Open", onClick: () => window.open(combined.external_url, "_blank", "noreferrer") },
      });
      onOpenChange(false);
      setName("");
      onCombined();
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange} title={`Combine ${plural(playlistIds.length, "playlist")}`}>
      <form className="flex flex-col gap-4 px-2 pb-2" onSubmit={(e) => { e.preventDefault(); combine(); }}>
        <TextField label="Name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Optional"
          hint="Without a name, TasteBud picks one with today's date." />
        <Button type="submit" disabled={busy}>{busy ? "Combining…" : "Combine"}</Button>
      </form>
    </Sheet>
  );
}
