from application.event_scanner.gig_preview import PreviewTrackSource
from infrastructure.spotify.gig_preview_source import SpotifyGigPreviewSource


def make_preview_track_source(user_id: str) -> PreviewTrackSource:
    return SpotifyGigPreviewSource(user_id=user_id)
