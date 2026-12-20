import { useState } from "react";
import { toast } from "sonner";
import { tracklists } from "../api/endpoints";
import type { Playlist, TracklistMatches } from "../api/types";
import { Cover } from "../components/Cover";
import { Header } from "../components/Header";
import { ExternalIcon } from "../components/icons";
import { MusicNav } from "../components/MusicNav";
import { Row } from "../components/Row";
import { Button, Checkbox, Notice, SectionHeading, TextField } from "../components/ui";
import { UserGate } from "../components/UserGate";
import { UserLine } from "../components/UserLine";
import { errorMessage, plural } from "../lib/format";
import { useUserId } from "../lib/user";

const PLACEHOLDER = "01. Bicep - Glue\n02. Fred again.. & Four Tet - Baby again..\n[12:30] ID - ID";
const defaultName = () => `Tracklist ${new Date().toLocaleDateString("en-GB").replaceAll("/", "-")}`;

export function TracklistPage() {
  const userId = useUserId();
  return (
    <>
      <Header title="Tracklist" subtitle={userId ? <UserLine userId={userId} /> : "Turn a pasted tracklist into a Spotify playlist."}>
        <MusicNav />
      </Header>
      <UserGate>{(id) => <TracklistImport key={id} userId={id} />}</UserGate>
    </>
  );
}

type Search = { status: "idle" } | { status: "busy" } | { status: "error"; error: string } | { status: "done"; result: TracklistMatches };

function TracklistImport({ userId }: { userId: string }) {
  const [text, setText] = useState("");
  const [search, setSearch] = useState<Search>({ status: "idle" });
  const [skipped, setSkipped] = useState<number[]>([]);
  const [name, setName] = useState(defaultName);
  const [creating, setCreating] = useState(false);
  const [created, setCreated] = useState<Playlist | null>(null);

  const find = async () => {
    setSearch({ status: "busy" });
    setSkipped([]);
    setCreated(null);
    try {
      setSearch({ status: "done", result: await tracklists.match(userId, text) });
    } catch (error) {
      setSearch({ status: "error", error: errorMessage(error) });
    }
  };

  const found = search.status === "done" ? search.result.matches.flatMap((m, i) => (m.track ? [{ index: i, line: m.line, track: m.track }] : [])) : [];
  const missing = search.status === "done"
    ? [...search.result.unparsed_lines, ...search.result.matches.filter((m) => !m.track).map((m) => m.line)]
    : [];
  const chosen = found.filter((f) => !skipped.includes(f.index));

  const create = async () => {
    setCreating(true);
    try {
      setCreated(await tracklists.createPlaylist(userId, name.trim() || "Tracklist", chosen.map((f) => f.track)));
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setCreating(false);
    }
  };

  return (
    <>
      <form className="flex flex-col gap-4 px-5 pt-5" onSubmit={(e) => { e.preventDefault(); if (text.trim()) find(); }}>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="tracklist" className="text-secondary font-semibold text-text-muted">Tracklist</label>
          <textarea id="tracklist" rows={8} value={text} onChange={(e) => setText(e.target.value)} placeholder={PLACEHOLDER}
            className="field rounded-row bg-raised px-4 py-3 text-body text-text placeholder:text-text-muted/70" />
          <p className="m-0 text-secondary text-text-muted">One "artist - title" per line. Numbers and timestamps are fine.</p>
        </div>
        <Button type="submit" disabled={!text.trim() || search.status === "busy"}>
          {search.status === "busy" ? "Searching Spotify…" : "Find tracks"}
        </Button>
      </form>

      {search.status === "busy" && <Notice tone="busy" title="Searching Spotify">Each line takes a moment; long sets take up to a minute.</Notice>}
      {search.status === "error" && <Notice tone="error" title="The search failed">{search.error}</Notice>}
      {search.status === "done" && found.length === 0 && (
        <Notice title="Nothing found">Spotify has none of these lines. Check that each one reads "artist - title".</Notice>
      )}
      {search.status === "done" && found.length > 0 && (
        <section aria-label="Found tracks">
          <SectionHeading aside={<span className="text-secondary text-text-muted">of {plural(found.length + missing.length, "line")}</span>}>
            {found.length} found
          </SectionHeading>
          <p className="m-0 px-5 pb-2 text-secondary text-text-muted">Untick a wrong version to leave it out.</p>
          <ul className="m-0 flex list-none flex-col px-2.5">
            {found.map(({ index, line, track }) => (
              <Row key={index}
                leading={<Cover seed={track.album_name || track.name} />}
                title={track.name}
                subtitle={<><span className="block truncate">{track.artist_names.join(", ")}</span><span className="block truncate">From: {line}</span></>}
                selected={!skipped.includes(index)}
                trailing={
                  <Checkbox label={`Include ${track.name}`} checked={!skipped.includes(index)}
                    onChange={(include) => setSkipped((s) => (include ? s.filter((i) => i !== index) : [...s, index]))} />
                }
              />
            ))}
          </ul>
          {missing.length > 0 && (
            <>
              <SectionHeading>Not found</SectionHeading>
              <ul className="m-0 flex list-none flex-col gap-1 px-5">
                {missing.map((line, i) => <li key={i} className="truncate text-secondary text-text-muted">{line}</li>)}
              </ul>
            </>
          )}
          <div className="flex flex-col gap-4 px-5 pt-6">
            {created ? (
              <>
                <p className="m-0 text-body"><span className="font-semibold">{created.name}</span> is in your Spotify.</p>
                <a href={created.external_url} target="_blank" rel="noreferrer"
                  className="inline-flex h-12 items-center justify-center gap-2 rounded-full bg-accent px-5 font-bold text-on-accent no-underline">
                  Open in Spotify <ExternalIcon />
                </a>
              </>
            ) : (
              <>
                <TextField label="Playlist name" value={name} onChange={(e) => setName(e.target.value)} />
                <Button onClick={create} disabled={creating || chosen.length === 0}>
                  {creating ? "Making the playlist…" : `Make playlist with ${plural(chosen.length, "track")}`}
                </Button>
              </>
            )}
          </div>
        </section>
      )}
    </>
  );
}
