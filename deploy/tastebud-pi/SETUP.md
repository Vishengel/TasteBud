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

## Things to know

- Spotify logins and the LastFM, Podiuminfo and geocoding caches live in the `tastebud_tastebud-cache` volume. They
  survive updates and reboots; only `docker compose down -v` deletes them.
- The image is built for arm64, so the Pi needs a 64-bit OS (`uname -m` prints `aarch64`).
