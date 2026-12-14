from domain.playlists.models import Playlist, TopTracksPeriod, Track


def make_track(uri: str, isrc: str | None = None, name: str = "", artist_names: list[str] | None = None) -> Track:
    return Track(uri=uri, isrc=isrc, name=name or uri, artist_names=artist_names or ["Artist"])


def make_playlist(playlist_id: str, name: str = "", n_tracks: int = 0) -> Playlist:
    return Playlist(
        id=playlist_id,
        name=name or playlist_id,
        external_url=f"https://open.spotify.com/playlist/{playlist_id}",
        n_tracks=n_tracks,
        owner_id="jelle",
    )


class FakeMusicProvider:
    """Music provider that keeps playlists in memory, so tests can check what was written."""

    def __init__(
        self,
        playlist_tracks: dict[str, list[Track]] | None = None,
        saved_tracks: list[Track] | None = None,
        top_tracks: dict[TopTracksPeriod, list[Track]] | None = None,
        search_results: dict[tuple[str, str], Track] | None = None,
    ):
        self.playlist_tracks = playlist_tracks or {}
        self.playlists = {playlist_id: make_playlist(playlist_id) for playlist_id in self.playlist_tracks}
        self.saved_tracks = saved_tracks or []
        self.top_tracks = top_tracks or {}
        self.search_results = search_results or {}
        self.searches: list[tuple[str, str]] = []
        self.n_created_playlists = 0

    def fetch_playlists(self) -> list[Playlist]:
        return [
            playlist.model_copy(update={"n_tracks": len(self.playlist_tracks[playlist_id])})
            for playlist_id, playlist in self.playlists.items()
        ]

    def fetch_playlist_tracks(self, playlist_id: str) -> list[Track]:
        return list(self.playlist_tracks[playlist_id])

    def fetch_saved_tracks(self) -> list[Track]:
        return list(self.saved_tracks)

    def fetch_top_tracks(self, period: TopTracksPeriod) -> list[Track]:
        return list(self.top_tracks.get(period, []))

    def search_track(self, artist_name: str, track_name: str) -> Track | None:
        self.searches.append((artist_name, track_name))
        return self.search_results.get((artist_name, track_name))

    def create_playlist(self, name: str, description: str) -> Playlist:
        self.n_created_playlists += 1
        playlist_id = f"created-{self.n_created_playlists}"
        self.playlists[playlist_id] = make_playlist(playlist_id, name=f"{name} ({description})")
        self.playlist_tracks[playlist_id] = []
        return self.playlists[playlist_id]

    def replace_playlist_tracks(self, playlist_id: str, track_uris: list[str]) -> None:
        self.playlist_tracks[playlist_id] = [Track(uri=uri) for uri in track_uris]

    def add_playlist_tracks(self, playlist_id: str, track_uris: list[str]) -> None:
        self.playlist_tracks[playlist_id] += [Track(uri=uri) for uri in track_uris]
