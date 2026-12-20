import { useMemo, useState } from "react";
import { toast } from "sonner";
import { eventScanner } from "../api/endpoints";
import type { EventSourceInfo, EventSourceType, LastFMPeriod, Show } from "../api/types";
import { Header } from "../components/Header";
import { CalendarIcon, ExternalIcon, MoreIcon } from "../components/icons";
import { Row } from "../components/Row";
import { Sheet, SheetAction } from "../components/Sheet";
import { Button, Notice, RoundButton, Select, SectionHeading, TextField, Toggle } from "../components/ui";
import { errorMessage, formatDate, plural, todayIso } from "../lib/format";
import { useLoad } from "../lib/useLoad";
import { getUserId } from "../lib/user";

type SortBy = "hype" | "date";
type Scan = { status: "idle" } | { status: "scanning" } | { status: "error"; error: string } | { status: "done"; shows: Show[]; ranked: boolean; from: string };

export function GigsPage() {
  const info = useLoad(eventScanner.info, "info");
  const [scan, setScan] = useState<Scan>({ status: "idle" });

  return (
    <>
      <Header title="Gigs" subtitle="Concerts near you, ranked by what you listen to." />
      {info.state.status === "loading" && <Notice tone="busy" title="Loading agendas" />}
      {info.state.status === "error" && (
        <Notice tone="error" title="Could not load the agendas" action={<Button variant="quiet" onClick={info.reload}>Try again</Button>}>
          {info.state.error}
        </Notice>
      )}
      {info.state.status === "ready" && (
        <>
          <ScanForm info={info.state.data} busy={scan.status === "scanning"}
            onScan={async (request) => {
              setScan({ status: "scanning" });
              try {
                const shows = await eventScanner.scan(request);
                setScan({ status: "done", shows, ranked: request.lastfm !== null, from: request.start_date });
              } catch (error) {
                setScan({ status: "error", error: errorMessage(error) });
              }
            }} />
          {scan.status === "scanning" && (
            <Notice tone="busy" title="Scanning the agenda">This takes a minute. You can keep this page open in the background.</Notice>
          )}
          {scan.status === "error" && <Notice tone="error" title="The scan failed">{scan.error}</Notice>}
          {scan.status === "done" && (
            <Results shows={scan.shows} ranked={scan.ranked} from={scan.from} maxPreviewArtists={info.state.data.max_preview_artists} />
          )}
        </>
      )}
    </>
  );
}

function ScanForm({ info, busy, onScan }: {
  info: EventSourceInfo;
  busy: boolean;
  onScan: (request: Parameters<typeof eventScanner.scan>[0]) => void;
}) {
  const [startDate, setStartDate] = useState(todayIso());
  const [enabled, setEnabled] = useState<Record<string, boolean>>(() =>
    Object.fromEntries(info.event_source_overviews.map((o) => [o.event_source_type, true])),
  );
  const [genres, setGenres] = useState<Record<string, string | null>>({});
  const [ranked, setRanked] = useState(false);
  const [username, setUsername] = useState("");
  const [period, setPeriod] = useState<LastFMPeriod>("12 months");

  const sources = info.event_source_overviews
    .filter((o) => enabled[o.event_source_type])
    .map((o) => ({ source: o.event_source_type as EventSourceType, genre: genres[o.event_source_type] ?? null }));
  const canScan = !busy && sources.length > 0 && (!ranked || username.trim() !== "");

  return (
    <form className="flex flex-col gap-4 px-5 pt-5"
      onSubmit={(event) => {
        event.preventDefault();
        if (!canScan) return;
        onScan({ start_date: startDate, sources, lastfm: ranked ? { username: username.trim(), period } : null });
      }}>
      <TextField label="From" type="date" value={startDate} min={todayIso()} onChange={(e) => setStartDate(e.target.value)} />
      {info.event_source_overviews.map((overview) => {
        const key = overview.event_source_type;
        const name = key.charAt(0).toUpperCase() + key.slice(1);
        return (
          <div key={key} className="flex flex-col gap-2">
            <Toggle label={`Agenda: ${name}`} checked={enabled[key] ?? false} onChange={(v) => setEnabled({ ...enabled, [key]: v })} />
            {enabled[key] && (
              <Select label="Genre" value={genres[key] ?? null} placeholder="All genres"
                options={overview.genres.map((genre) => ({ value: genre, label: genre }))}
                onChange={(genre) => setGenres({ ...genres, [key]: genre })} />
            )}
          </div>
        );
      })}
      <Toggle label="Rank by my LastFM plays" checked={ranked} onChange={setRanked} />
      {ranked && (
        <>
          <TextField label="LastFM username" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" />
          <Select label="Listening period" value={period}
            options={info.lastfm_periods.map((p) => ({ value: p, label: p }))}
            onChange={(p) => p && setPeriod(p)} />
        </>
      )}
      <Button type="submit" disabled={!canScan}>{busy ? "Scanning…" : "Find shows"}</Button>
    </form>
  );
}

function Results({ shows, ranked, from, maxPreviewArtists }: { shows: Show[]; ranked: boolean; from: string; maxPreviewArtists: number }) {
  const [query, setQuery] = useState("");
  const [onlyForMe, setOnlyForMe] = useState(false);
  const [sortBy, setSortBy] = useState<SortBy>(ranked ? "hype" : "date");
  const [openShow, setOpenShow] = useState<Show | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const filtered = shows.filter((show) => {
      if (onlyForMe && !show.hype && show.similar_to.length === 0) return false;
      if (!needle) return true;
      const { event } = show;
      return [...event.artists.map((a) => a.name), event.venue.name ?? "", event.venue.location?.city ?? ""]
        .some((text) => text.toLowerCase().includes(needle));
    });
    return filtered.sort((a, b) =>
      sortBy === "hype" ? (b.hype ?? 0) - (a.hype ?? 0) : a.event.date.localeCompare(b.event.date),
    );
  }, [shows, query, onlyForMe, sortBy]);

  const download = async (events: Show["event"][]) => {
    try {
      await eventScanner.downloadCalendar(events);
    } catch (error) {
      toast.error(errorMessage(error));
    }
  };

  if (shows.length === 0) {
    return <Notice title="No shows found">Nothing on the agenda from {formatDate(from)}. Try another genre or an earlier date.</Notice>;
  }

  return (
    <section aria-label="Shows">
      <SectionHeading aside={<span className="text-secondary text-text-muted">from {formatDate(from)}</span>}>
        {plural(shows.length, "show")}
      </SectionHeading>
      <div className="flex flex-col gap-3 px-5 pb-2">
        <TextField label="Filter" placeholder="Artist, city or venue" value={query} onChange={(e) => setQuery(e.target.value)} type="search" />
        {ranked && <Toggle label="Only shows for me" checked={onlyForMe} onChange={setOnlyForMe} />}
        {ranked && (
          <Select label="Order" value={sortBy} onChange={(v) => v && setSortBy(v)}
            options={[{ value: "hype", label: "Most hype first" }, { value: "date", label: "Soonest first" }]} />
        )}
        <div className="flex flex-wrap gap-2.5 pt-1">
          <Button variant="quiet" onClick={() => setPreviewOpen(true)} disabled={visible.length === 0}>Preview as playlist</Button>
          <Button variant="quiet" onClick={() => download(visible.map((s) => s.event))} disabled={visible.length === 0}>
            <CalendarIcon /> Add all to calendar
          </Button>
        </div>
      </div>
      {visible.length === 0 ? (
        <Notice title="No shows match">Clear the filter to see all {plural(shows.length, "show")}.</Notice>
      ) : (
        <ul className="m-0 flex list-none flex-col px-2.5 pt-2">
          {visible.map((show, index) => (
            <ShowRow key={`${show.event.url ?? ""}-${index}`} show={show} ranked={ranked} onMore={() => setOpenShow(show)} />
          ))}
        </ul>
      )}
      <Sheet open={openShow !== null} onOpenChange={(open) => !open && setOpenShow(null)}
        title={openShow ? openShow.event.artists.map((a) => a.name).join(", ") : ""}>
        {openShow?.event.url && (
          <a href={openShow.event.url} target="_blank" rel="noreferrer"
            className="flex min-h-13 items-center gap-3 rounded-row px-3 text-track font-semibold text-text no-underline hover:bg-raised-strong">
            <ExternalIcon /> Open the event page
          </a>
        )}
        {openShow && (
          <SheetAction onClick={() => { download([openShow.event]); setOpenShow(null); }}>
            <CalendarIcon /> Add to calendar
          </SheetAction>
        )}
      </Sheet>
      <PreviewSheet open={previewOpen} onOpenChange={setPreviewOpen} shows={visible} maxArtists={maxPreviewArtists} ranked={ranked} />
    </section>
  );
}

function ShowRow({ show, ranked, onMore }: { show: Show; ranked: boolean; onMore: () => void }) {
  const { event } = show;
  const date = new Date(`${event.date}T12:00:00`);
  const place = [event.venue.name, event.venue.location?.city, show.distance_km != null ? `${Math.round(show.distance_km)} km` : null]
    .filter(Boolean)
    .join(" · ");
  return (
    <Row
      leading={
        <span aria-hidden="true" className="flex size-12 shrink-0 flex-col items-center justify-center rounded-cover bg-raised leading-none">
          <span className="text-[19px] font-[750]">{date.getDate()}</span>
          <span className="pt-0.5 text-[11px] font-semibold text-text-muted">{date.toLocaleDateString("en-GB", { month: "short" })}</span>
        </span>
      }
      title={event.artists.map((a) => a.name).join(", ")}
      subtitle={
        <>
          <span className="sr-only">{formatDate(event.date)}, </span>
          {place}
          {show.similar_to.length > 0 && <span className="block truncate">Like {show.similar_to.join(", ")}</span>}
          {ranked && show.hype != null && show.hype > 0 && <HypeBar hype={show.hype} />}
        </>
      }
      trailing={<RoundButton label="Show options" onClick={onMore} className="text-text-muted"><MoreIcon /></RoundButton>}
    />
  );
}

function HypeBar({ hype }: { hype: number }) {
  const value = Math.round(hype);
  return (
    <span className="mt-1.5 flex items-center gap-2" title={`${value}% of your most played artist`}>
      <span className="h-1.5 w-24 overflow-hidden rounded-full bg-raised-strong">
        <span className="block h-full rounded-full bg-accent" style={{ width: `${Math.min(value, 100)}%` }} />
      </span>
      <span className="text-[12px] font-semibold text-text">{value}</span>
    </span>
  );
}

function PreviewSheet({ open, onOpenChange, shows, maxArtists, ranked }: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  shows: Show[];
  maxArtists: number;
  ranked: boolean;
}) {
  const [userId, setUserIdDraft] = useState(getUserId);
  const [perArtist, setPerArtist] = useState<"1" | "2" | "3">("2");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Awaited<ReturnType<typeof eventScanner.previewPlaylist>> | null>(null);

  const create = async () => {
    setBusy(true);
    try {
      setResult(await eventScanner.previewPlaylist({
        user_id: userId.trim(),
        events: shows.map((s) => s.event),
        playlist_name: `TasteBud gigs from ${formatDate(shows[0]?.event.date ?? todayIso())}`,
        n_tracks_per_artist: Number(perArtist),
      }));
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Sheet open={open} onOpenChange={(next) => { onOpenChange(next); if (!next) setResult(null); }} title="Preview these shows">
      {result ? (
        <div className="flex flex-col gap-3 px-2 pb-2">
          <p className="m-0 text-body">
            <span className="font-semibold">{result.playlist.name}</span> is in your Spotify, with {plural(result.playlist.n_tracks, "track")}.
          </p>
          {result.missing_artist_names.length > 0 && (
            <p className="m-0 text-secondary text-text-muted">Not found on Spotify: {result.missing_artist_names.join(", ")}</p>
          )}
          <a href={result.playlist.external_url} target="_blank" rel="noreferrer"
            className="inline-flex h-12 items-center justify-center gap-2 rounded-full bg-accent px-5 font-bold text-on-accent no-underline">
            Open in Spotify <ExternalIcon />
          </a>
        </div>
      ) : (
        <form className="flex flex-col gap-4 px-2 pb-2" onSubmit={(e) => { e.preventDefault(); if (userId.trim()) create(); }}>
          <p className="m-0 text-secondary text-text-muted">
            A playlist with the top tracks of up to {maxArtists} artists, {ranked ? "highest hype first" : "soonest first"}.
          </p>
          <TextField label="Your Spotify user ID" value={userId} onChange={(e) => setUserIdDraft(e.target.value)} autoComplete="username" />
          <Select label="Tracks per artist" value={perArtist} onChange={(v) => v && setPerArtist(v)}
            options={[{ value: "1", label: "1 track" }, { value: "2", label: "2 tracks" }, { value: "3", label: "3 tracks" }]} />
          <Button type="submit" disabled={busy || !userId.trim()}>{busy ? "Making the playlist…" : "Make playlist"}</Button>
        </form>
      )}
    </Sheet>
  );
}
