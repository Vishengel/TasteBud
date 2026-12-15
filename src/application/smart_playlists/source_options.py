from domain.playlists.models import Playlist, TopTracksPeriod
from domain.smart_playlists.models import SourceKind, TrackSource

TOP_TRACKS_LABELS: dict[TopTracksPeriod, str] = {
    TopTracksPeriod.SHORT: "Top tracks, last 4 weeks",
    TopTracksPeriod.MEDIUM: "Top tracks, last 6 months",
    TopTracksPeriod.LONG: "Top tracks, last year",
}
HISTORY_SOURCES: list[TrackSource] = [
    TrackSource(kind=SourceKind.FORGOTTEN_FAVOURITES, label="Forgotten favourites: loved a year ago, not lately"),
    TrackSource(kind=SourceKind.NEW_DISCOVERIES, label="New discoveries: first played this month"),
]


def get_source_options(playlists: list[Playlist], has_listening_history: bool) -> list[TrackSource]:
    """Get the sources a user can pick for a smart playlist, in the order to show them."""
    return [
        TrackSource(kind=SourceKind.SAVED_TRACKS, label="Liked Songs"),
        *(HISTORY_SOURCES if has_listening_history else []),
        *[
            TrackSource(kind=SourceKind.TOP_TRACKS, label=label, period=period)
            for period, label in TOP_TRACKS_LABELS.items()
        ],
        # TasteBud's own playlists are left out, so a smart playlist can't feed on itself
        *[
            TrackSource(kind=SourceKind.PLAYLIST, label=playlist.name, playlist_id=playlist.id)
            for playlist in playlists
            if not playlist.generated_by_tastebud
        ],
    ]
