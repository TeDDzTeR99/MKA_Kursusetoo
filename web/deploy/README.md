# Deploying the web wiki

The site runs as one Docker container behind SWAG at `https://eldenring.teddzter.com`.

## First time

1. Clone the repo on the server:
   `git clone https://github.com/TeDDzTeR99/MKA_Kursusetoo.git && cd MKA_Kursusetoo/web`
2. `cp .env.example .env` and fill it in:
   - `SWAG_NETWORK`: the network SWAG is on. Find it with `docker inspect swag --format '{{json .NetworkSettings.Networks}}'`.
   - `ERW_CONTACT_EMAIL` and `ERW_LOG_RETENTION`: shown on `/about` and `/privacy`.
3. Check that SWAG's certificate covers `eldenring`. Either it is a wildcard (`SUBDOMAINS=wildcard` with DNS validation), or `eldenring` is added to `SUBDOMAINS`.
4. Copy `deploy/eldenring.subdomain.conf` into SWAG's `config/nginx/proxy-confs/`.
5. In Cloudflare DNS, add a proxied (orange cloud) record for `eldenring`, the same kind your other SWAG subdomains use.
6. In the Cloudflare dashboard, turn these off for the domain, so Cloudflare adds nothing to the pages:
   - Web Analytics / Real User Monitoring
   - Scrape Shield → Email Address Obfuscation
   - Speed → Rocket Loader
   - Zaraz
7. Make SWAG see visitors' real IP addresses instead of Cloudflare's. Otherwise the search rate limit treats every visitor as one, and fail2ban can't block anyone. SWAG's Cloudflare real IP mod does this: add `linuxserver/mods:swag-cloudflare-real-ip` to SWAG's `DOCKER_MODS` and follow the mod's readme. Skip this step if your other subdomains already have it.
8. `docker compose up -d --build`. The first build converts 2,380 pictures and takes a few minutes.
9. `docker restart swag`, then open `https://eldenring.teddzter.com`.

## Updating the data

On the PC, run the imports, commit and push. Then on the server, from `MKA_Kursusetoo/web`:

```
git pull && docker compose up -d --build
```

## Checks

- `docker compose ps` shows the container as `healthy`.
- `curl -sI https://eldenring.teddzter.com | grep -i content-security` shows the CSP header.
