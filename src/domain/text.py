import re
import unicodedata

WHITESPACE_PATTERN: re.Pattern[str] = re.compile(r"\s+")


def normalize_name(name: str) -> str:
    # Spotify and LastFM spell the same artist or title with different case, accents and spacing
    without_accents = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    return WHITESPACE_PATTERN.sub(" ", without_accents).strip().casefold()
