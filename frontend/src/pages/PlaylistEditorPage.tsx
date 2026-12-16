import { useMemo, useState } from "react";
import { useSearchParams } from "react-router";
import { toast } from "sonner";
import { editor, playlists as playlistsApi } from "../api/endpoints";
import type { EditResponse, Playlist, SortKey, Track } from "../api/types";
import { useBottomBar } from "../app/bottomBar";
import { Cover } from "../components/Cover";
import { Header } from "../components/Header";
import { CloseIcon, ExternalIcon, MoreIcon } from "../components/icons";
import { MusicNav } from "../components/MusicNav";
import { Row } from "../components/Row";
import { SelectionAction, SelectionBar } from "../components/SelectionBar";
import { Sheet, SheetAction } from "../components/Sheet";
import { Button, Notice, RoundButton, Select, TextField, Toggle } from "../components/ui";
import { UserGate } from "../components/UserGate";
import { UserLine } from "../components/UserLine";
import { errorMessage, formatDuration, plural } from "../lib/format";
import { useLoad } from "../lib/useLoad";
import { useUserId } from "../lib/user";

const SORT_LABELS: Record<SortKey, string> = { name: "Title", artist: "Artist", album: "Album", duration: "Length" };

export function PlaylistEditorPage() {
  const userId = useUserId();
  if (userId) return <Editor userId={userId} />;
  return (
    <>
      <Header title="Edit playlist" subtitle="Reorder, move and remove tracks in bulk."><MusicNav /></Header>
      <UserGate>{() => null}</UserGate>
    </>
  );
}

function Editor({ userId }: { userId: string }) {
  const [params, setParams] = useSearchParams();
  const playlistId = params.get("playlist");
  const list = useLoad(() => playlistsApi.list(userId), userId);
  const own = list.state.status === "ready" ? list.state.data.filter((p) => p.owner_id === userId) : [];
  const playlist = own.find((p) => p.id === playlistId) ?? null;

  const pick = (id: string | null) => setParams(id ? { playlist: id } : {});

  const picker = (
    <Select label="Playlist" value={playlist?.id ?? null} placeholder="Pick one of your playlists"
      options={own.map((p) => ({ value: p.id, label: p.name }))} onChange={pick} />
  );

  if (list.state.status === "loading") {
    return (
      <>
        <Header title="Edit playlist" subtitle={<UserLine userId={userId} />}><MusicNav /></Header>
        <Notice tone="busy" title="Loading your playlists" />
      </>
    );
  }
  if (list.state.status === "error") {
    return (
      <>
        <Header title="Edit playlist" subtitle={<UserLine userId={userId} />}><MusicNav /></Header>
        <Notice tone="error" title="Could not load your playlists" action={<Button variant="quiet" onClick={list.reload}>Try again</Button>}>
          {list.state.error}
        </Notice>
      </>
    );
  }
  if (!playlist) {
    return (
      <>
        <Header title="Edit playlist" subtitle={<UserLine userId={userId} />}>
          <MusicNav />
          {picker}
        </Header>
        {playlistId ? (
          <Notice title="That playlist is not yours">TasteBud can only edit playlists you own. Pick another one above.</Notice>
        ) : (
          <Notice title="Pick a playlist">Then hold a track to pick it, or tap ⋯ for its options.</Notice>
        )}
      </>
    );
  }
  return <TrackEditor key={playlist.id} userId={userId} playlist={playlist} others={own.filter((p) => p.id !== playlist.id)} picker={picker} />;
}

function TrackEditor({ userId, playlist, others, picker }: {
  userId: string;
  playlist: Playlist;
  others: Playlist[];
  picker: React.ReactNode;
}) {
  const loaded = useLoad(() => editor.tracks(userId, playlist.id), playlist.id);
  const [picked, setPicked] = useState<number[]>([]);
  const [query, setQuery] = useState("");
  const [undoStack, setUndoStack] = useState<Track[][]>([]);
  const [busy, setBusy] = useState(false);
  const [trackSheet, setTrackSheet] = useState<number | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [sortOpen, setSortOpen] = useState(false);
  const [target, setTarget] = useState<{ action: "copy" | "move"; positions: number[] } | null>(null);

  const tracks = loaded.state.status === "ready" ? loaded.state.data : [];
  const toggle = (position: number) =>
    setPicked((ps) => (ps.includes(position) ? ps.filter((p) => p !== position) : [...ps, position].sort((a, b) => a - b)));

  /** Runs one edit against Spotify. The server checks the playlist did not change meanwhile and returns the new order. */
  const run = async (describe: string, edit: () => Promise<EditResponse>, undoable = true) => {
    if (busy) return;
    setBusy(true);
    try {
      const result = await edit();
      if (undoable) setUndoStack((stack) => [...stack, tracks]);
      loaded.set(result.tracks);
      setPicked([]);
      toast.success(describe);
    } catch (error) {
      toast.error(errorMessage(error), { duration: 8000 });
    } finally {
      setBusy(false);
    }
  };

  const remove = (positions: number[]) =>
    run(`Removed ${plural(positions.length, "track")}`, () => editor.remove(userId, playlist.id, tracks, positions));

  const undo = async () => {
    const previous = undoStack.at(-1);
    if (!previous || busy) return;
    setBusy(true);
    try {
      const result = await editor.save(userId, playlist.id, tracks, previous);
      setUndoStack((stack) => stack.slice(0, -1));
      loaded.set(result.tracks);
      toast.success("Undid the last change");
    } catch (error) {
      toast.error(errorMessage(error), { duration: 8000 });
    } finally {
      setBusy(false);
    }
  };

  const deduplicate = async () => {
    setMenuOpen(false);
    await run("Removed duplicates", () => editor.deduplicate(userId, playlist.id, tracks).then((result) => {
      if (result.n_changed_tracks === 0) throw new Error("No duplicates found");
      return result;
    }));
  };

  const sendTo = async (destination: Playlist) => {
    if (!target) return;
    const { action, positions } = target;
    setTarget(null);
    if (action === "copy") {
      setBusy(true);
      try {
        const chosen = positions.map((p) => tracks[p]);
        const { n_copied_tracks } = await editor.copy(userId, playlist.id, chosen, destination.id);
        setPicked([]);
        toast.success(`Copied ${plural(n_copied_tracks, "track")} to ${destination.name}`);
      } catch (error) {
        toast.error(`Copying failed: ${errorMessage(error)}`);
      } finally {
        setBusy(false);
      }
      return;
    }
    await run(`Moved ${plural(positions.length, "track")} to ${destination.name}`,
      () => editor.move(userId, playlist.id, tracks, positions, destination.id), false);
    // Undoing a move would only restore this playlist and leave the copies behind, so it is not offered
    setUndoStack([]);
  };

  const bar = useMemo(
    () =>
      picked.length > 0 ? (
        <SelectionBar count={picked.length}>
          <SelectionAction onClick={() => setTarget({ action: "copy", positions: picked })} disabled={busy || others.length === 0}>Copy</SelectionAction>
          <SelectionAction onClick={() => setTarget({ action: "move", positions: picked })} disabled={busy || others.length === 0}>Move</SelectionAction>
          <SelectionAction strong onClick={() => remove(picked)} disabled={busy}>Remove</SelectionAction>
          <RoundButton label="Stop picking" onClick={() => setPicked([])} className="text-ground"><CloseIcon /></RoundButton>
        </SelectionBar>
      ) : null,
    [picked, busy, tracks, others.length],
  );
  useBottomBar(bar);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const all = tracks.map((track, position) => ({ track, position }));
    if (!needle) return all;
    return all.filter(({ track }) =>
      [track.name, track.album_name, ...track.artist_names].some((text) => text.toLowerCase().includes(needle)));
  }, [tracks, query]);

  const totalMs = tracks.reduce((sum, t) => sum + (t.duration_ms ?? 0), 0);
  const selecting = picked.length > 0;
  const sheetTrack = trackSheet !== null ? tracks[trackSheet] : null;

  return (
    <>
      <Header title={playlist.name} back="/playlist-manager"
        art={<Cover seed={playlist.name} size={88} />}
        subtitle={loaded.state.status === "ready" ? `${plural(tracks.length, "track")} · ${Math.round(totalMs / 60000)} min` : <UserLine userId={userId} />}
        actions={
          <>
            {undoStack.length > 0 && <Button variant="quiet" className="h-11" onClick={undo} disabled={busy}>Undo</Button>}
            <RoundButton label="Playlist options" onClick={() => setMenuOpen(true)} className="bg-ground/35 text-text"><MoreIcon /></RoundButton>
          </>
        }>
        <MusicNav />
        {picker}
      </Header>

      {playlist.generated_by_tastebud && (
        <p className="m-0 px-5 pt-4 text-secondary text-text-muted">
          TasteBud made this playlist. If it is a smart playlist, its next sync undoes your edits.
        </p>
      )}
      {loaded.state.status === "loading" && <Notice tone="busy" title="Loading tracks" />}
      {loaded.state.status === "error" && (
        <Notice tone="error" title="Could not load the playlist" action={<Button variant="quiet" onClick={loaded.reload}>Try again</Button>}>
          {loaded.state.error}
        </Notice>
      )}
      {loaded.state.status === "ready" && tracks.length === 0 && <Notice title="This playlist is empty">Add tracks in Spotify or copy some here from another playlist.</Notice>}
      {loaded.state.status === "ready" && tracks.length > 0 && (
        <>
          <div className="px-5 pt-4 pb-2">
            <TextField label="Search tracks" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Title, artist or album" />
          </div>
          {visible.length === 0 && <Notice title="No tracks match">Clear the search to see all {plural(tracks.length, "track")}.</Notice>}
          <ul className="m-0 flex list-none flex-col px-2.5" aria-busy={busy}>
            {visible.map(({ track, position }) => (
              <Row key={`${position}-${track.uri}`}
                leading={<Cover seed={track.album_name || track.name} />}
                title={track.name}
                subtitle={`${track.artist_names.join(", ")} · ${track.album_name}`}
                selected={picked.includes(position)}
                onClick={() => (selecting ? toggle(position) : setTrackSheet(position))}
                onLongPress={() => toggle(position)}
                trailing={
                  <>
                    <span className="text-secondary text-text-muted tabular-nums">{formatDuration(track.duration_ms)}</span>
                    <RoundButton label={`Options for ${track.name}`} onClick={() => setTrackSheet(position)} className="text-text-muted"><MoreIcon /></RoundButton>
                  </>
                }
              />
            ))}
          </ul>
        </>
      )}

      <Sheet open={sheetTrack !== null} onOpenChange={(open) => !open && setTrackSheet(null)} title={sheetTrack?.name ?? ""}>
        {sheetTrack && trackSheet !== null && (
          <>
            <p className="m-0 px-3 pb-2 text-secondary text-text-muted">{sheetTrack.artist_names.join(", ")} · {sheetTrack.album_name}</p>
            <SheetAction onClick={() => { toggle(trackSheet); setTrackSheet(null); }}>
              {picked.includes(trackSheet) ? "Unpick" : "Pick, to edit several at once"}
            </SheetAction>
            {others.length > 0 && (
              <>
                <SheetAction onClick={() => { setTarget({ action: "copy", positions: [trackSheet] }); setTrackSheet(null); }}>Copy to another playlist</SheetAction>
                <SheetAction onClick={() => { setTarget({ action: "move", positions: [trackSheet] }); setTrackSheet(null); }}>Move to another playlist</SheetAction>
              </>
            )}
            <SheetAction tone="danger" onClick={() => { remove([trackSheet]); setTrackSheet(null); }}>Remove from this playlist</SheetAction>
          </>
        )}
      </Sheet>

      <Sheet open={menuOpen} onOpenChange={setMenuOpen} title={playlist.name}>
        <SheetAction onClick={() => { setMenuOpen(false); setSortOpen(true); }}>Sort…</SheetAction>
        <SheetAction onClick={deduplicate}>Remove duplicates</SheetAction>
        <a href={playlist.external_url} target="_blank" rel="noreferrer"
          className="flex min-h-13 items-center gap-3 rounded-row px-3 text-track font-semibold text-text no-underline hover:bg-raised-strong">
          <ExternalIcon /> Open in Spotify
        </a>
      </Sheet>

      <SortSheet open={sortOpen} onOpenChange={setSortOpen}
        onSort={(key, descending) => {
          setSortOpen(false);
          run(`Sorted by ${SORT_LABELS[key].toLowerCase()}`, () => editor.sort(userId, playlist.id, tracks, key, descending));
        }} />

      <Sheet open={target !== null} onOpenChange={(open) => !open && setTarget(null)}
        title={target ? `${target.action === "copy" ? "Copy" : "Move"} ${plural(target.positions.length, "track")} to` : ""}>
        <ul className="m-0 flex list-none flex-col p-0">
          {others.map((p) => (
            <Row key={p.id} leading={<Cover seed={p.name} size={40} />} title={p.name} subtitle={plural(p.n_tracks, "track")} onClick={() => sendTo(p)} />
          ))}
        </ul>
      </Sheet>
    </>
  );
}

function SortSheet({ open, onOpenChange, onSort }: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSort: (key: SortKey, descending: boolean) => void;
}) {
  const [descending, setDescending] = useState(false);
  return (
    <Sheet open={open} onOpenChange={onOpenChange} title="Sort by">
      <div className="px-3"><Toggle label="Reverse order" checked={descending} onChange={setDescending} /></div>
      {(Object.keys(SORT_LABELS) as SortKey[]).map((key) => (
        <SheetAction key={key} onClick={() => onSort(key, descending)}>{SORT_LABELS[key]}</SheetAction>
      ))}
      <p className="m-0 px-3 pt-2 text-secondary text-text-muted">You can undo a sort straight after.</p>
    </Sheet>
  );
}
