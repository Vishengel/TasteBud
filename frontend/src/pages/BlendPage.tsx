import { useState } from "react";
import { blend as blendApi } from "../api/endpoints";
import type { BlendResponse } from "../api/types";
import { Cover } from "../components/Cover";
import { Header } from "../components/Header";
import { CloseIcon, ExternalIcon, PlusIcon } from "../components/icons";
import { Row } from "../components/Row";
import { Button, Notice, RoundButton, SectionHeading, Slider, TextField } from "../components/ui";
import { friendTones, initials } from "../lib/colour";
import { errorMessage, plural, todayIso } from "../lib/format";
import { getUserId } from "../lib/user";

type Run = { status: "idle" } | { status: "busy" } | { status: "error"; error: string } | { status: "done"; result: BlendResponse };

export function BlendPage() {
  const [me, setMe] = useState(getUserId);
  const [friends, setFriends] = useState<string[]>([""]);
  const [name, setName] = useState("");
  const [size, setSize] = useState(50);
  const [run, setRun] = useState<Run>({ status: "idle" });

  const people = [me, ...friends].map((id) => id.trim()).filter(Boolean);
  const canBlend = me.trim() !== "" && people.length >= 2 && run.status !== "busy";

  const start = async () => {
    setRun({ status: "busy" });
    try {
      const result = await blendApi.create({
        initiator: { user_id: me.trim() },
        participants: friends.map((id) => id.trim()).filter(Boolean).map((user_id) => ({ user_id })),
        config: { playlist_name: name.trim() || `[BLEND] ${people.join(" + ")} ${todayIso()}`, target_size: size },
      });
      setRun({ status: "done", result });
    } catch (error) {
      setRun({ status: "error", error: errorMessage(error) });
    }
  };

  return (
    <>
      <Header title="Blend" subtitle="One playlist from the top tracks of you and your friends." />
      <form className="flex flex-col gap-4 px-5 pt-5" onSubmit={(e) => { e.preventDefault(); if (canBlend) start(); }}>
        <h2 className="m-0 text-section font-bold">Who is in it</h2>
        <TextField label="Your Spotify user ID" value={me} onChange={(e) => setMe(e.target.value)} autoComplete="username" />
        {friends.map((friend, index) => (
          <div key={index} className="flex items-end gap-2">
            <div className="flex-1">
              <TextField label={`Friend ${index + 1}`} value={friend} placeholder="Their Spotify user ID"
                onChange={(e) => setFriends(friends.map((f, i) => (i === index ? e.target.value : f)))} />
            </div>
            {friends.length > 1 && (
              <RoundButton label={`Remove friend ${index + 1}`} className="mb-0.5 text-text-muted"
                onClick={() => setFriends(friends.filter((_, i) => i !== index))}><CloseIcon /></RoundButton>
            )}
          </div>
        ))}
        <Button variant="text" className="self-start" onClick={() => setFriends([...friends, ""])}><PlusIcon /> Add a friend</Button>
        <p className="m-0 text-secondary text-text-muted">Everyone connects their Spotify once, on the Friends tab.</p>

        <h2 className="m-0 pt-2 text-section font-bold">Playlist</h2>
        <TextField label="Name" value={name} onChange={(e) => setName(e.target.value)} placeholder="[BLEND] you + friend, with today's date" />
        <Slider label="Size" value={size} min={20} max={100} step={5} onChange={setSize} format={(v) => `${v} tracks`} />
        <Button type="submit" disabled={!canBlend}>{run.status === "busy" ? "Blending…" : "Make the blend"}</Button>
      </form>

      {run.status === "busy" && <Notice tone="busy" title="Blending">Reading everyone's top tracks. This takes a few seconds.</Notice>}
      {run.status === "error" && <Notice tone="error" title="The blend failed">{run.error}</Notice>}
      {run.status === "done" && <BlendResult result={run.result} />}
    </>
  );
}

function BlendResult({ result }: { result: BlendResponse }) {
  const { playlist, tracks } = result;
  return (
    <section aria-label="Your blend" className="pt-4">
      <div className="mx-5 flex items-center gap-4 rounded-row bg-sleeve p-4">
        <Cover seed={playlist.name} size={64} />
        <div className="min-w-0 flex-1">
          <p className="m-0 truncate text-track font-bold">{playlist.name}</p>
          <p className="m-0 text-secondary text-[#D3E2D9]">
            {plural(tracks.length, "track")} · {result.n_shared_tracks} shared · {result.n_expansion_tracks} discoveries
          </p>
        </div>
      </div>
      <div className="flex flex-wrap gap-2 px-5 pt-3">
        {Object.entries(result.n_tracks_per_contributor).map(([userId, n]) => {
          const [background, color] = friendTones(userId);
          return (
            <span key={userId} className="inline-flex h-9 items-center gap-2 rounded-full bg-raised pr-3.5 pl-1.5 text-secondary">
              <span className="flex size-6 items-center justify-center rounded-full text-[10px] font-bold" style={{ background, color }}>{initials(userId)}</span>
              {userId}: {n}
            </span>
          );
        })}
      </div>
      <div className="px-5 pt-4">
        <a href={playlist.external_url} target="_blank" rel="noreferrer"
          className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-full bg-accent px-5 font-bold text-on-accent no-underline">
          Open in Spotify <ExternalIcon />
        </a>
      </div>
      <SectionHeading>Tracks</SectionHeading>
      <ol className="m-0 flex list-none flex-col px-2.5">
        {tracks.map((track) => {
          const shared = track.contributor_ids.length > 1;
          const first = track.contributor_ids[0];
          return (
            <Row key={track.uri}
              leading={<Cover seed={track.name} badge={first ? { userId: first } : undefined} />}
              title={track.name || track.uri}
              highlight={shared}
              subtitle={
                <>
                  <span className="block truncate">{track.artist_names.join(", ")}</span>
                  {shared && <span className="block truncate font-semibold text-accent">Shared by {track.contributor_ids.join(", ")}</span>}
                </>
              }
            />
          );
        })}
      </ol>
    </section>
  );
}
