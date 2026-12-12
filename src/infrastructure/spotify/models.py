from typing import Any

from pydantic import BaseModel, model_validator

from infrastructure.spotify.config import TASTEBUD_PLAYLIST_WATERMARK


class SpotifyPlaylist(BaseModel):
    name: str
    href: str
    external_url: str
    id: str
    description: str
    tracks_url: str
    n_tracks: int
    collaborative: bool
    owner_id: str
    generated_by_tastebud: bool | None = None

    @classmethod
    def from_spotify_playlist_dict(cls, spotify_playlist_dict: dict[str, Any]):
        # Spotify renamed "tracks" to "items" in February 2026; accept both
        items = spotify_playlist_dict.get("items") or spotify_playlist_dict["tracks"]
        return cls(
            name=spotify_playlist_dict["name"],
            href=spotify_playlist_dict["href"],
            external_url=spotify_playlist_dict["external_urls"]["spotify"],
            id=spotify_playlist_dict["id"],
            description=spotify_playlist_dict["description"],
            tracks_url=items["href"],
            n_tracks=items["total"],
            collaborative=spotify_playlist_dict["collaborative"],
            owner_id=spotify_playlist_dict["owner"]["id"],
        )

    @model_validator(mode="after")
    def set_generated_by_tastebud(self):
        if self.generated_by_tastebud is None:
            self.generated_by_tastebud = TASTEBUD_PLAYLIST_WATERMARK in self.description
        return self

    def __hash__(self):
        return hash(self.id)


class SpotifyTrack(BaseModel):
    uri: str

    @classmethod
    def from_spotify_track_dict(cls, spotify_track_dict: dict[str, Any]):
        # Spotify renamed each playlist entry's "track" to "item" in February 2026; accept both
        track = spotify_track_dict.get("item") or spotify_track_dict["track"]
        return cls(uri=track["uri"])
