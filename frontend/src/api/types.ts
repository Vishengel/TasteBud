/** Mirrors of the FastAPI response and request models the pages use. */

export type Artist = { name: string; playcount?: number | null };
export type Coordinates = { lat: number; lon: number };
export type Location = {
  country?: string | null;
  country_code?: string | null;
  state?: string | null;
  city?: string | null;
  street?: string | null;
  street_number?: string | null;
  postal_code?: string | null;
  coordinates?: Coordinates | null;
};
export type Venue = { name?: string | null; location?: Location | null };
export type Event = { artists: Artist[]; date: string; venue: Venue; url?: string | null };

export type EventSourceType = "podiuminfo";
export type LastFMPeriod = "Overall" | "7 days" | "1 month" | "3 months" | "6 months" | "12 months";

export type EventSourceInfo = {
  event_source_overviews: { event_source_type: EventSourceType; genres: string[] }[];
  lastfm_periods: LastFMPeriod[];
  max_preview_artists: number;
};
export type ScanShowsRequest = {
  start_date: string;
  sources: { source: EventSourceType; genre: string | null }[];
  lastfm: { username: string; period: LastFMPeriod } | null;
};
export type Show = { event: Event; hype: number | null; similar_to: string[]; distance_km: number | null };

export type Playlist = {
  id: string;
  name: string;
  external_url: string;
  n_tracks: number;
  owner_id: string;
  generated_by_tastebud: boolean;
};
export type GigPreviewResponse = { playlist: Playlist; missing_artist_names: string[] };

export type Track = {
  uri: string;
  name: string;
  artist_names: string[];
  album_name: string;
  isrc?: string | null;
  duration_ms?: number | null;
};
export type TracklistMatches = { matches: { line: string; track: Track | null }[]; unparsed_lines: string[] };
export type EditResponse = { tracks: Track[]; n_changed_tracks: number };
export type SortKey = "name" | "artist" | "album" | "duration";

export type TopTracksPeriod = "short" | "medium" | "long";
export type SourceKind = "playlist" | "saved_tracks" | "top_tracks" | "forgotten_favourites" | "new_discoveries";
export type TrackSource = {
  kind: SourceKind;
  label: string;
  playlist_id?: string | null;
  period?: TopTracksPeriod | null;
};
export type SmartPlaylistRules = { deduplicate: boolean; max_n_tracks: number | null };
export type SmartPlaylist = {
  id: number;
  user_id: string;
  name: string;
  sources: TrackSource[];
  rules: SmartPlaylistRules;
  target_playlist_id: string | null;
  last_synced_at: string | null;
  last_sync_error: string | null;
  n_tracks: number | null;
};
export type SmartPlaylistDraft = { name: string; sources: TrackSource[]; rules: SmartPlaylistRules };

export type ScoredTrack = {
  uri: string;
  platform: string;
  score: number;
  artist_ids: string[];
  name: string;
  artist_names: string[];
  contributor_ids: string[];
};
export type BlendRequest = {
  initiator: { user_id: string };
  participants: { user_id: string }[];
  config: { playlist_name: string; target_size: number };
};
export type BlendResponse = {
  playlist: Playlist;
  tracks: ScoredTrack[];
  n_shared_tracks: number;
  n_tracks_per_contributor: Record<string, number>;
  n_expansion_tracks: number;
};

export type Profile = { user_id: string; display_name: string };
