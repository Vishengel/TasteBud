from domain.blend.models import Platform, ScoredTrack, UserTasteProfile
from domain.playlists.models import Playlist
from infrastructure.spotify.client import SpotifyClient
from infrastructure.spotify.time_range import TimeRange

_TIME_WEIGHT_KEY_TO_RANGE: dict[str, TimeRange] = {
    "long": TimeRange.LONG,
    "medium": TimeRange.MEDIUM,
    "short": TimeRange.SHORT,
}


def _track_dict_to_scored_track(track_dict: dict, score: float, contributor_ids: list[str]) -> ScoredTrack:
    return ScoredTrack(
        uri=track_dict["uri"],
        platform=Platform.SPOTIFY,
        score=score,
        artist_ids=[artist["id"] for artist in track_dict["artists"]],
        name=track_dict.get("name", ""),
        artist_names=[artist["name"] for artist in track_dict["artists"]],
        contributor_ids=contributor_ids,
    )


class SpotifyAdapter:
    PLATFORM = Platform.SPOTIFY

    def __init__(self, user_id: str, client: SpotifyClient | None = None):
        self._client = client or SpotifyClient(user_id=user_id)

    def get_taste_profile(self, user_id: str, time_weights: dict[str, float]) -> UserTasteProfile:
        scores: dict[str, float] = {}
        track_dicts_by_uri: dict[str, dict] = {}

        for key, weight in time_weights.items():
            tracks = self._client.fetch_top_tracks(time_range=_TIME_WEIGHT_KEY_TO_RANGE[key])
            for rank, track_dict in enumerate(tracks, start=1):
                uri = track_dict["uri"]
                scores[uri] = scores.get(uri, 0.0) + weight / rank
                track_dicts_by_uri.setdefault(uri, track_dict)

        scored_tracks = [
            _track_dict_to_scored_track(track_dicts_by_uri[uri], score, contributor_ids=[user_id])
            for uri, score in scores.items()
        ]
        top_artist_ids = list(dict.fromkeys(artist_id for track in scored_tracks for artist_id in track.artist_ids))

        return UserTasteProfile(
            user_id=user_id,
            platform=self.PLATFORM,
            scored_tracks=scored_tracks,
            top_artist_ids=top_artist_ids,
        )

    def get_artist_top_tracks(self, artist_id: str) -> list[ScoredTrack]:
        tracks = self._client.fetch_artist_top_tracks(artist_id)
        return [_track_dict_to_scored_track(track_dict, score=0.0, contributor_ids=[]) for track_dict in tracks]

    def create_playlist(self, user_id: str, name: str, track_uris: list[str], description: str = "") -> Playlist:
        playlist_dict = self._client.user_playlist_create(
            user=user_id, name=name, public=False, description=description
        )
        playlist_id = playlist_dict["id"]
        self._client.replace_tracks_in_playlist(playlist_id, track_uris)
        return Playlist(
            id=playlist_id,
            name=playlist_dict["name"],
            external_url=playlist_dict["external_urls"]["spotify"],
            n_tracks=len(track_uris),
            owner_id=user_id,
            generated_by_tastebud=True,
        )
