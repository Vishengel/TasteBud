import re
from dataclasses import dataclass

from domain.text import normalize_name

# Hyphen, en dash and em dash, written as escapes because the dashes look alike
DASH_CLASS: str = r"[-\u2013\u2014]"
# "Artist - Title" with a spaced hyphen, en dash or em dash; unspaced hyphens occur inside names ("Jay-Z")
SEPARATOR_PATTERN: re.Pattern[str] = re.compile(rf"\s+{DASH_CLASS}\s+")
# "[00:12]", "00:12:34", "(1:02:03) -" before a set's track
TIMESTAMP_PATTERN: re.Pattern[str] = re.compile(rf"^[\[(]?\d{{1,2}}(?::\d{{2}}){{1,2}}[\])]?\s*{DASH_CLASS}?\s*")
# "01.", "1)", "#1", "12:" before a track
NUMBERING_PATTERN: re.Pattern[str] = re.compile(r"^(?:#\d{1,3}[.):]?|\d{1,3}[.):])\s*")
# "1 - Artist - Title"; only stripped when a separator is left over, so "2 Unlimited - No Limit" stays intact
SPACED_NUMBERING_PATTERN: re.Pattern[str] = re.compile(rf"^\d{{1,3}}\s+{DASH_CLASS}\s+")
# Label names and similar notes at the end of a line: "Title [Drumcode]"
TRAILING_SQUARE_BRACKETS_PATTERN: re.Pattern[str] = re.compile(r"(?:\s*\[[^\]]*\])+\s*$")
BRACKETED_TEXT_PATTERN: re.Pattern[str] = re.compile(r"\s*[(\[][^)\]]*[)\]]")
ARTIST_JOIN_PATTERN: re.Pattern[str] = re.compile(
    r"\s+(?:&|and|x|vs\.?|feat\.?|ft\.?|featuring)\s+|\s*,\s*",
    flags=re.IGNORECASE,
)
FEATURING_PATTERN: re.Pattern[str] = re.compile(r"\s+(?:feat\.?|ft\.?|featuring)\s+.*$", flags=re.IGNORECASE)
# DJs list tracks that aren't out yet as "ID - ID"
UNRELEASED_TRACK_NAMES: set[str] = {"id", "?", "??", "???", "unknown"}


@dataclass(frozen=True)
class TracklistEntry:
    line: str
    # Tracklists usually read "Artist - Title", but not always, so the matcher also tries them the other way round
    artist_name: str
    track_name: str

    @property
    def is_unreleased(self) -> bool:
        return normalize_name(self.artist_name) in UNRELEASED_TRACK_NAMES or (
            normalize_name(self.track_name) in UNRELEASED_TRACK_NAMES
        )


@dataclass(frozen=True)
class ParsedTracklist:
    entries: list[TracklistEntry]
    # Lines with text but no "artist - title" shape, shown back so the user can fix them
    unparsed_lines: list[str]


def _strip_line_prefixes(line: str) -> str:
    line = TIMESTAMP_PATTERN.sub("", line)
    line = NUMBERING_PATTERN.sub("", line)
    without_spaced_numbering = SPACED_NUMBERING_PATTERN.sub("", line)
    if SEPARATOR_PATTERN.search(without_spaced_numbering):
        return without_spaced_numbering
    return line


def _parse_line(line: str) -> TracklistEntry | None:
    cleaned_line = TRAILING_SQUARE_BRACKETS_PATTERN.sub("", _strip_line_prefixes(line.strip()))
    parts = SEPARATOR_PATTERN.split(cleaned_line, maxsplit=1)
    if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
        return None
    return TracklistEntry(line=line.strip(), artist_name=parts[0].strip(), track_name=parts[1].strip())


def parse_tracklist(text: str) -> ParsedTracklist:
    entries: list[TracklistEntry] = []
    unparsed_lines: list[str] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if entry := _parse_line(line):
            entries.append(entry)
        else:
            unparsed_lines.append(line.strip())
    return ParsedTracklist(entries=entries, unparsed_lines=unparsed_lines)


def get_primary_artist_name(artist_name: str) -> str:
    # The search checks one artist name, and the first of "A & B" or "A feat. B" is the one Spotify lists first
    return ARTIST_JOIN_PATTERN.split(artist_name, maxsplit=1)[0].strip()


def get_bare_track_name(track_name: str) -> str:
    # Spotify writes "Title (Original Mix)" or "Title (feat. X)" as plain "Title" more often than not
    without_brackets = BRACKETED_TEXT_PATTERN.sub("", track_name)
    return FEATURING_PATTERN.sub("", without_brackets).strip()
