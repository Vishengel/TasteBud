import { api, ApiError, readErrorMessage } from "./client";
import type {
  BlendRequest,
  BlendResponse,
  EditResponse,
  Event,
  EventSourceInfo,
  GigPreviewResponse,
  Playlist,
  Profile,
  ScanShowsRequest,
  Show,
  SmartPlaylist,
  SmartPlaylistDraft,
  SortKey,
  Track,
  TrackSource,
  TracklistMatches,
} from "./types";

const enc = encodeURIComponent;

export const eventScanner = {
  info: () => api.get<EventSourceInfo>("/event-scanner-api/api/v1/events/find"),
  scan: (body: ScanShowsRequest) =>
    api.post<{ shows: Show[] }>("/event-scanner-api/api/v1/shows/scan", body).then((r) => r.shows),
  previewPlaylist: (body: { user_id: string; events: Event[]; playlist_name: string; n_tracks_per_artist: number }) =>
    api.post<GigPreviewResponse>("/event-scanner-api/api/v1/shows/preview-playlist", body),
  /** The calendar is a file, so it is fetched as a blob and handed to the browser as a download. */
  async downloadCalendar(events: Event[]): Promise<void> {
    const response = await fetch("/event-scanner-api/api/v1/shows/calendar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ events }),
    });
    if (!response.ok) {
      throw new ApiError(response.status, readErrorMessage(await response.json().catch(() => null), "No calendar"));
    }
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = events.length === 1 ? "tastebud-show.ics" : "tastebud-shows.ics";
    link.click();
    URL.revokeObjectURL(url);
  },
};

export const playlists = {
  list: (userId: string) =>
    api.get<{ playlists: Playlist[] }>(`/playlist-manager-api/api/v1/playlists/${enc(userId)}`).then((r) => r.playlists),
  combine: (userId: string, playlistIds: string[], name: string | null) =>
    api
      .post<{ combined_playlist: Playlist }>(`/playlist-manager-api/api/v1/playlists/${enc(userId)}/combine`, {
        playlist_ids: playlistIds,
        combined_playlist_name: name,
      })
      .then((r) => r.combined_playlist),
};

const editorPath = (userId: string, playlistId: string, action: string) =>
  `/playlist-editor-api/api/v1/playlists/${enc(userId)}/${enc(playlistId)}/${action}`;

export const editor = {
  tracks: (userId: string, playlistId: string) =>
    api.get<{ tracks: Track[] }>(editorPath(userId, playlistId, "tracks")).then((r) => r.tracks),
  save: (userId: string, playlistId: string, loaded: Track[], next: Track[]) =>
    api.post<EditResponse>(editorPath(userId, playlistId, "save"), { loaded_tracks: loaded, new_tracks: next }),
  remove: (userId: string, playlistId: string, loaded: Track[], positions: number[]) =>
    api.post<EditResponse>(editorPath(userId, playlistId, "remove"), { loaded_tracks: loaded, positions }),
  deduplicate: (userId: string, playlistId: string, loaded: Track[]) =>
    api.post<EditResponse>(editorPath(userId, playlistId, "deduplicate"), { loaded_tracks: loaded }),
  sort: (userId: string, playlistId: string, loaded: Track[], sortKey: SortKey, descending: boolean) =>
    api.post<EditResponse>(editorPath(userId, playlistId, "sort"), {
      loaded_tracks: loaded,
      sort_key: sortKey,
      descending,
    }),
  copy: (userId: string, playlistId: string, tracks: Track[], targetPlaylistId: string) =>
    api.post<{ n_copied_tracks: number }>(editorPath(userId, playlistId, "copy"), {
      tracks,
      target_playlist_id: targetPlaylistId,
    }),
  move: (userId: string, playlistId: string, loaded: Track[], positions: number[], targetPlaylistId: string) =>
    api.post<EditResponse>(editorPath(userId, playlistId, "move"), {
      loaded_tracks: loaded,
      positions,
      target_playlist_id: targetPlaylistId,
    }),
};

const smartPath = (userId: string, rest = "") => `/smart-playlists-api/api/v1/smart-playlists/${enc(userId)}${rest}`;

export const smartPlaylists = {
  list: (userId: string) =>
    api.get<{ smart_playlists: SmartPlaylist[] }>(smartPath(userId)).then((r) => r.smart_playlists),
  sources: (userId: string) => api.get<{ sources: TrackSource[] }>(smartPath(userId, "/sources")).then((r) => r.sources),
  create: (userId: string, draft: SmartPlaylistDraft) => api.post<SmartPlaylist>(smartPath(userId), draft),
  update: (userId: string, id: number, draft: SmartPlaylistDraft) =>
    api.put<SmartPlaylist>(smartPath(userId, `/${id}`), draft),
  remove: (userId: string, id: number) => api.delete<string>(smartPath(userId, `/${id}`)),
  sync: (userId: string, id: number) => api.post<SmartPlaylist>(smartPath(userId, `/${id}/sync`)),
};

const tracklistPath = (userId: string, action: string) => `/tracklist-import-api/api/v1/tracklists/${enc(userId)}/${action}`;

export const tracklists = {
  match: (userId: string, text: string) => api.post<TracklistMatches>(tracklistPath(userId, "match"), { text }),
  createPlaylist: (userId: string, name: string, tracks: Track[]) =>
    api.post<{ playlist: Playlist }>(tracklistPath(userId, "playlist"), { name, tracks }).then((r) => r.playlist),
};

export const blend = {
  create: (body: BlendRequest) => api.post<BlendResponse>("/blend-api/api/v1/blend", body),
};

export const spotifyAuth = {
  authorizeUrl: (userId: string) =>
    api.get<{ url: string }>(`/spotify-auth-api/api/v1/authorize-url?user_id=${enc(userId)}`).then((r) => r.url),
  profile: (userId: string) => api.get<Profile>(`/spotify-auth-api/api/v1/profile/${enc(userId)}`),
};
