# Design

The visual and interaction rules for the TasteBud React frontend (tickets 118-122).
Chosen by Jelle on 2026-12-15 (ticket 117) from the mockups on the design canvas:
https://claude.ai/artifact/FZDUhB16ZBMUJscaiHSGkz. The reference screens are
"C with B's recipe" (4), "scrolled" (5), "Menu as a sheet" (7) and
"Flat tab bar, like Spotify" (9) and "Album covers, initials as badge" (10). Product context is in `PRODUCT.md`.

## Direction: Sleeve colour

Dark, roomy and friendly. Each playlist takes its colour from its cover, the way
a record sleeve sets the mood. Big round touch targets for one thumb and short
sessions. People are visible: every track shows who brought it in, as a small badge
on its album cover.

## Colour

| Token | Hex | Use |
|---|---|---|
| `ground` | `#0E1F18` | App background, tab bar |
| `sleeve` | `#1F4A38` | Default header colour of a playlist; replaced by a colour taken from its cover |
| `raised` | `#1B3529` | Sheets, selected row (`#1F3B2F`), menu groups |
| `raised-strong` | `#2C5643` | Active item inside a raised surface |
| `text` | `#F1F5EF` | Main text, icons |
| `text-muted` | `#A7BDB1` | Artist names, secondary text, inactive tabs |
| `accent` | `#F5A3B5` | The one primary action per screen, now-playing title, checkmarks |
| `on-accent` | `#2A0F18` | Text and icons on `accent` |

- One accent only. It marks the primary action (Sync now, Start a party, Remove in
  the selection bar) and the track that is playing. Never decoration.
- The header colour comes from the cover. Darken it until `text` on it passes 4.5:1;
  fall back to `sleeve`.
- Friend colours (the initials badges): pink `#F5A3B5`, yellow `#F2D27A`, green
  `#8FC9AE`, then more of like lightness. Sources that are not a person (Discover
  Weekly, Liked Songs) use `raised-strong` with `text`.
- All text meets WCAG AA (4.5:1, 3:1 from 24 px).

## Type

One family: **Bricolage Grotesque** (Google Fonts, variable `opsz` 12-96, `wght` 400-800).

| Role | Size / line height | Weight |
|---|---|---|
| Playlist title (expanded header) | 32-36 px / 1.0, letter-spacing -0.03em, `opsz` 96 | 750 |
| Playlist title (collapsed header) | 20 px / 1.1 | 750 |
| Section heading ("47 tracks") | 20 px | 700 |
| Track title | 17 px | 600 |
| Body, buttons | 16 px | 600-700 |
| Secondary (artist, hints) | 14 px | 400 |
| Tab labels | 12 px | 500, active 700 |

Sentence case everywhere. No all-caps labels, no monospace.

## Shape and spacing

- 8 px spacing grid. Screen side padding 20 px for content, 10-16 px for lists and bars.
- Radii follow size: pills and round buttons are fully round, rows 18 px, the header's
  bottom corners 28 px, sheets 28 px on top, cover art 14-16 px.
- Touch targets are at least 44 px; primary buttons 48 px tall.
- Lists are plain rows on the ground, not cards. Rows are about 60 px tall.

## Layout of a playlist screen

From top to bottom:

1. **Header in the sleeve colour**: back button and options button (44 px round, on a
   translucent dark disc), cover, title, a line saying who and what feeds it, and when it
   last updated.
2. **Recipe row**: the smart playlist's rule chain collapsed to one line
   ("3 sources, no doubles, max 50, shuffle") with source dots, beside a round accent
   Sync button. Tapping the row expands the steps; tapping a step edits just that step.
3. **Track list**: album cover (48 px, radius 8 px) with a 22 px initials badge on its
   bottom-right corner for who added it (ringed in `ground`), then title, artist, a
   now-playing marker, and a `⋯` button per track.
4. **Mini player** above the tab bar: album cover, what is playing, on which device, pause.
5. **Tab bar**: flat, full width, icon plus small label, no background shape.

When the list scrolls, the header collapses into one bar: back, small cover, title,
the recipe line and the Sync button. Scrolling back to the top expands it again.

## Navigation

- A flat bottom tab bar with four groups: **Music** (playlists, smart playlists, party
  mode), **Taste** (listening history, blend with friends), **Gigs**, **Friends**
  (friends and accounts). One tap to switch; the active tab is shown by colour and weight.
- Inside a group, the screen itself offers the sub-sections.
- Top-left is always "back" to the previous level, never the menu.
- The grouped menu sheet (screen 7) is the overview of everything; it is kept as a
  pattern for a "more" view if the groups outgrow four tabs.

## Interaction patterns

- **Tap a track** plays it on the user's own Spotify device (Spotify Connect).
  When a party is running, the same tap adds the track to the party queue instead.
- **`⋯` on a track** opens a bottom sheet: play, add to queue or party, add to playlist,
  remove, details.
- **Hold a track** enters selection mode: checkboxes appear, a "Done" button replaces the
  hint above the list, and a selection bar ("2 picked", Move, Add to…, Remove) replaces
  the mini player and tab bar. Only one bar sits at the bottom at a time.
- Sheets slide up from the bottom over a dimmed screen and close by dragging down or
  tapping outside.
- Motion only answers an action (sheet opening, header collapsing, selection appearing).
  Respect `prefers-reduced-motion`.

## Words

- English, plain verbs, sentence case. A button says what happens: "Sync now",
  "Add to…", "Remove", "Start a party".
- An action keeps its name: "Sync now" leads to "Synced 2 h ago".
- Empty and error states say what to do next, without apologising.

## Ban list

- Cards everywhere (owner's ban). Use rows and sections on the ground.
- Two bars stacked at the bottom while selecting.
- Gradient washes as decoration, glow effects, emoji as icons.
- All-caps eyebrow labels, monospace data labels, "→" on buttons.
- Invented stats, testimonials or fake data in the UI.
- More than one accent colour per screen.

## Laptop

Phone leads. On wider screens the same screen sits in a centred column (max 480 px)
first; a two-pane layout (playlist list beside the open playlist) comes later.
