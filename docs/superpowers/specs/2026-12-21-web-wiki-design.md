# Elden Ring Wiki on the web: design

## Intent

The owner wants their own Elden Ring wiki to replace Fextralife and similar sites, which are slow, full of ads and track visitors. It is first of all a tool for the owner to look up items, often on a phone while playing.

The desktop app (WinForms, .NET Framework 4.7.2) only runs on Windows. This project puts the same data on the web, served from the owner's home server.

## Goals

- All 13 item categories that are in the desktop app today are on the web, each with a list and a details page:
  - weapons, shields, arrows & bolts, armor, talismans, sorceries, incantations, ashes of war, spirit ashes, consumables, crafting materials, upgrade materials, key items
- Search across every category.
- A JSON API under `/api/...` that returns the same data the pages show.
- Fast on a phone.
- Reachable from anywhere through the owner's own domain.
- Adding a new category later (bosses are next) means one new import, one data function, one template and one route.

## Non-goals (for now)

- bosses, NPCs, quests, locations, map, builds
- editing in the browser, accounts, comments, user data of any kind
- changes to the desktop app: it stays in the repo as it is, but it is not developed further

## Anti-goals (a failure even if it works)

- Any request to a third party: no ads, analytics, CDNs, Google Fonts or external scripts. Every byte comes from the owner's server.
- Tracking of any kind. The only cookie allowed is the language choice.
- Slow or heavy pages on a phone.

## Constraints

- **Data:**
  - The data already exists in `MKA_KursuseToo/elden_ring_weapons.db` (SQLite, about 5 MB, 23 tables).
  - The pictures already exist in `MKA_KursuseToo/Images/<kind>/<id>.png` (2,380 files, 169 MB). The kinds are ammo, armor, ash_of_war, consumable, crafting_material, incantation, key_item, shield, sorcery, spirit_ash, talisman, upgrade_material and weapon.
  - The site only reads the data. It never writes.
- **Where the data comes from:** the existing Python import scripts in `MKA_KursuseToo/Database/` build the database from the game files on the owner's Windows PC. The web app does not re-import anything.
- **Server:** Ubuntu with Docker, at the owner's home. The owner has a domain.
- **Repo:** everything new goes into `web/` in this repo.

## Approaches considered

1. **C# ASP.NET Core API + HTML/JS.**
   - It keeps the owner's C# skills in use.
   - The repo would have two languages, and the helpers the import scripts already have (`category_of`, `grade`, the KINDS tables) would need rewriting in C#.
   - It turned out very little of the desktop C# code can be reused: about 1,700 lines, mostly WinForms UI.
2. **Python FastAPI + HTML.** Picked.
   - The repo stays in one language, and the import helpers can be imported directly.
   - `sqlite3` is in the standard library, and FastAPI gives API docs at `/docs` for free.
   - Bosses later means the import and the API sit in one codebase.
   - What it gives up: no compiler catching type errors.
3. **A static site generated at build time and served by nginx.**
   - It is the fastest option and has nothing to attack.
   - Rejected because it has no API, which the owner asked for, and search would have to run in the browser.

## What has been decided

- **Stack:** Python with FastAPI, uvicorn and Jinja2 templates.
- **Pages are rendered on the server, and the API uses the same data functions:**
  - For each category there is one function that returns plain dicts.
  - `/api/...` returns those dicts as JSON. The page routes pass them to a template.
  - Every page has a real URL, so the back button, links and bookmarks all work.
  - Pages need little or no JavaScript (my call: faster on a phone and less code).
  - Picking a weapon's affinity and upgrade level is a normal GET form, like `/weapons/123?affinity=heavy&level=25`. My call: it needs no JavaScript.
  - Search works as a normal form. A small script that searches as you type is allowed, but the page must work without it.
- **Pages:**
  - Home: the 13 category cards.
  - Category list: items grouped by their kind, like the desktop app's `ShowKinds` / `ShowKindItems`. Weapons are grouped by weapon type.
  - Details: title, picture, and a two-column "infobox" with field names on the left and values on the right. Empty values are left out. This matches `InfoboxView.AddRow`.
  - Search results: grouped by category.
- **Details content matches the desktop app field for field.** The reference is the `*View.cs` files and `DetailedView.cs`. Things to carry over include:
  - weapons: damage, scaling and requirements per affinity and level, and passive effects
  - crafting materials: "Used to craft" with ×n
  - bell bearings and cookbooks: what they unlock
  - upgrade materials: costs
- **Look:** the desktop app's dark theme with gold accents (colours in `MKA_KursuseToo/Theme.cs`). Fonts are Georgia for titles and the system font for text, and none are loaded from outside. The layout puts the phone first and also works on desktop.
- **Language:**
  - The UI comes in Estonian and English, with labels taken from `Resources.resx` / `Resources.et.resx`.
  - Item names and descriptions are English only, because that is all the database has.
  - The default comes from the browser's Accept-Language. A switch stores the choice in a first-party cookie.
  - My call: this keeps the desktop app's two languages.
- **Database:** opened read-only (`file:...?mode=ro`) with parameterised queries only.
- **Deployment:**
  - The server already runs SWAG (linuxserver.io's nginx, Let's Encrypt and fail2ban).
  - The app is one container in `web/docker-compose.yml`. It joins SWAG's Docker network and publishes no ports of its own.
  - SWAG proxies to it through a new `eldenring.subdomain.conf` proxy config, which is kept in `web/deploy/` and copied into SWAG's `proxy-confs`. There is no separate `cloudflared` service: SWAG's existing setup in front of it stays as it is.
  - The database and `Images/` are mounted read-only from the repo clone, not baked into the image.
- **Address:** `https://eldenring.teddzter.com`. DNS is on Cloudflare.
- **Public, read-only.** Because it is public:
  - The search route is rate-limited in the SWAG proxy config (`limit_req`).
  - Pictures are converted to WebP when the image is built, to save the home upload. PNG stays in the repo as the source.
  - `robots.txt` allows indexing (my call: it is a public wiki; change to `Disallow` if the owner prefers not to be found).
  - `/docs` (the API docs) stays public. It is read-only data.
- **Cloudflare dashboard checklist** for the owner, to keep the no-third-party rule. Turn off for the domain:
  - Web Analytics / RUM
  - Email Address Obfuscation
  - Rocket Loader
  - Zaraz
  - automatic HTML changes of any kind
  Cloudflare itself is accepted as the one party that sees the traffic.
- **Getting code and data to the server:** the database and `Images/` are already tracked in git, and the repo is public. The server keeps a clone of the repo and the image is built there. The compose file mounts the db and `Images/` from that clone. My call: no copy script and no registry.
- **Data update:** the owner runs the imports on the PC and pushes. On the server, `git pull && docker compose up -d --build`.
- **API consumers:** only these pages and the owner's own use. My call: no version in the URL, no CORS, plain dicts that change along with the templates. Version the API later if a bot or app needs a stable format.
- **Tests:** pytest with FastAPI's TestClient against the real database. Each category gets a list test and one known details value, checked against the desktop app (for example the Arrow: 45 physical damage, 99 carried). The no-third-party rule also gets a test: no `http(s)://` to other hosts in the rendered pages.

## Left to the builder

- folder layout inside `web/`
- the exact URL scheme for pages and the API, within the shapes above
- how labels move from `.resx` into Python: read them at startup, or a one-time converted file
- styling details within the theme

## Settled with the owner

- Cloudflare is accepted, and the DNS is already there.
- The wiki is public, at `eldenring.teddzter.com`.
- The server runs SWAG. Check at deploy time:
  - the name of its Docker network
  - that its certificate covers the subdomain (wildcard, or `eldenring` added to `SUBDOMAINS`)
