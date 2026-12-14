# TasteBud on the Raspberry Pi

GitHub Actions builds `ghcr.io/vishengel/tastebud:latest` on every push to master, for `linux/arm64` and
`linux/amd64`, so the Pi only needs this folder's `compose.yaml` and a `.env`, no clone of the repo.

The stack is managed with [Dockge](https://github.com/louislam/dockge) (`http://<pi ip>:5001`), which keeps each
stack in `/opt/stacks/<name>/`.

## Create the stack

In Dockge: **+ Compose**, name it `tastebud`, paste this folder's `compose.yaml`, and fill the `.env` editor below it
with the keys from `.env.example`.

- Keep the name `tastebud`: the volumes are named after the stack, so another name starts with empty ones and
  everyone has to connect Spotify again.
- `SPOTIPY_REDIRECT_URI` must also be listed under Redirect URIs in the Spotify developer dashboard. Spotify only
  accepts `https://` addresses, or `http://127.0.0.1` for the machine itself, so `http://<pi ip>:8000/...` is refused.
  To connect Spotify from other devices, serve TasteBud over HTTPS (for example `tailscale serve 8000`) and use that
  address.

Without Dockge, the same by hand:

```bash
sudo mkdir -p /opt/stacks/tastebud && cd /opt/stacks/tastebud
sudo curl -fsSLO https://raw.githubusercontent.com/Vishengel/TasteBud/master/deploy/tastebud-pi/compose.yaml
sudo nano .env
```

## Start and update

**Deploy** in Dockge, or `docker compose pull && docker compose up -d` in `/opt/stacks/tastebud`. TasteBud is then
on `http://<pi ip>:8000`.

**Update** in Dockge pulls the latest image and restarts. To go back to an earlier build, replace `latest` in
`compose.yaml` with that commit's full hash.

## Import your listening history

Smart playlists can draw on your listening history. It lives in `data/tastebud.sqlite3` in the
`tastebud_tastebud-data` volume, and you fill it once from the Spotify export and LastFM; after that TasteBud adds
new LastFM scrobbles every hour by itself.

1. Request the **Extended streaming history** on Spotify's privacy page (not the normal account data). It can take
   up to 30 days. Unzip it on the Pi.
2. Copy the folder with the `Streaming_History_Audio_*.json` files into the container and import it, with your
   Spotify user ID (shown on the Connect page):

   ```bash
   docker cp ~/Spotify\ Extended\ Streaming\ History tastebud:/app/data/spotify-export && docker exec tastebud python3 /app/src/interface/cli/import_spotify_history.py --export_dir /app/data/spotify-export --user_id <spotify user id>
   ```

3. Link your LastFM account and import its scrobbles. The full history takes a while: LastFM sends 50 per request.

   ```bash
   docker exec tastebud python3 /app/src/interface/cli/import_lastfm_history.py --user_id <spotify user id> --lastfm_username <lastfm name>
   ```

Both imports can run again without counting plays twice. For the time the export covers, the Spotify plays count,
and a LastFM scrobble is only kept when Spotify has no play of that song within 5 minutes of it, which is a play from
another player.

## Things to know

- After this update, everyone has to connect Spotify once more on the Connect page: smart playlists and the editor
  need permission to read private playlists. Until then their smart playlists show "not connected".

- Spotify logins and the LastFM, Podiuminfo and geocoding caches live in the `tastebud_tastebud-cache` volume. They
  survive updates and reboots; only `docker compose down -v` deletes them.
- The image is built for arm64, so the Pi needs a 64-bit OS (`uname -m` prints `aarch64`).
