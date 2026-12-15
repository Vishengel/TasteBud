# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primarily a small group of friends (at most 5 Spotify users), plus the owner. Private, not public; self-hosted on the owner's Raspberry Pi.
Main device is the phone; laptop use comes later and must work, but phone leads.
Jobs: build and keep up shared and personal playlists, edit playlists quickly, and (later) look back on their listening taste.

## Product Purpose

A broad personal app around music services and taste, connecting Spotify and Last.fm.
Current focus, in order:
1. Smart playlists: combined playlists that keep themselves up to date.
2. Fast, user-friendly playlist editing.
3. Taste history from Spotify and Last.fm.
4. Later: party mode, a central queue/playlist playing at a party where guests add tracks from Spotify, Tidal and other services.

Success: friends reach for TasteBud instead of Spotify for building and maintaining playlists together.

## Positioning

Works across services and across people: combines Spotify data from several friends with Last.fm history, and keeps derived playlists updated automatically. That is something Spotify's own app does not do.

## Operating Context

- Used on a phone, casually, often in short sessions; each user signs in with their own Spotify account (OAuth, "Connect").
- Data sources: Spotify API, Last.fm (API and scraping), Podiuminfo (Dutch concert listings).
- Runs on a Raspberry Pi at home for a handful of users.
- Later, at parties: one shared queue playing centrally, guests adding tracks from their own phones and services (Spotify, Tidal, others). Cross-service track matching and guest access are not designed yet.

## Capabilities and Constraints

- Existing pages are demos, not final features: Events (concerts from Podiuminfo ranked by Last.fm relevance), Playlists (combine Spotify playlists), Blend (shared playlist from several Spotify users), Connect (Spotify login).
- Frontend is being migrated from NiceGUI to React (tickets 116-122; this design work is ticket 117). Backend stays Python/FastAPI.
- Spotify developer-mode limits apply: small, allow-listed user group.
- UI language: English.
- Concerts (events ranked by listening taste) stay in scope.
- Undecided: any further fixed constraints.

## Brand Commitments

- Name: TasteBud.
- Avoid "cards everywhere" (owner's ban list).
- Owner likes a dark theme (preference, not a fixed visual direction). The current indigo-on-navy styling in `src/interface/ui/layout.py` is not binding; no concrete design picture yet.

## Evidence on Hand

- Real data only through connected Spotify and Last.fm accounts; no testimonials, usage stats or press. Do not fabricate any.

## Product Principles

1. Phone first: every core task fits a thumb and a short session.
2. Playlists that maintain themselves beat playlists you have to rebuild.
3. Editing must be fast; fewer steps than Spotify for the same change.
4. Built for a few friends who know each other, not for strangers or growth.
