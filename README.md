<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/lockup-dark.svg">
  <img src="assets/brand/lockup-light.svg" width="440" alt="Smart Display System">
</picture>

**A live task board for the screens you already own.**

Self-hosted digital signage for offices, schools, labs and shared spaces. Publish tasks, announcements, images and short videos from a protected admin panel; TV and browser viewers update automatically.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-local-003B57?logo=sqlite&logoColor=white) ![SSE](https://img.shields.io/badge/Live-SSE-6D28D9) ![License](https://img.shields.io/badge/License-MIT-16a34a) ![Version](https://img.shields.io/badge/Version-0.1.1-381565)

[Getting started](#quick-start) · [Features](#features) · [Architecture](docs/architecture.mermaid) · [Requirements](docs/REQUIREMENTS.md) · [Changelog](CHANGELOG.md) · [Contributing](#contributing)

</div>

> [!IMPORTANT]
> **Your screens, your identity.** Start with an empty board and a neutral logo placeholder. Choose a display name, authorize your Editors, then publish your own announcements. No sample employees, hard-coded company domain or bundled business data.

## Why use it?

Traditional signage platforms often require extensive configuration before displaying a single announcement. Smart Display System favors a smaller workflow:

**Create an item → optionally schedule its display window → publish → watch it update on connected screens.**

No separate database server, no mandatory container platform, and no paid cloud service for the local viewer. Your tasks and uploaded media stay on your host.

## Features

| Feature | Status |
| --- | --- |
| Task and announcement CRUD | Available |
| Durable SQLite storage and immediate saves | Available |
| Live browser updates with SSE and reconnection | Available |
| Adaptive TV grid and automatic page rotation | Available |
| Fullscreen presentation mode | Available |
| JPEG, PNG, WebP, GIF, MP4, WebM uploads (up to 25 MiB) | Available |
| Editor sign-in via Google, server-side allowlist | Available (requires your own OAuth client) |
| Public read-only display | Available |
| Deadline validation and computed overdue status | Available |
| Optional show-from / show-until visibility windows | Available; independent of due dates |
| Configurable instance timezone (IANA) | Available; defaults to UTC |
| Day/Night themes and responsive interfaces | Available |
| Styles, icons and fonts served by the app; viewing needs no internet access | Available |
| Global selected weekday | Available |
| Multiple TV channels via `?channel=lobby` | Available, same backend and global selected weekday |
| Custom uploaded logo and configurable display name | Available |
| Recurring tasks and distinct display/expiry schedule | Planned |
| Per-screen playlists and remote fleet monitoring | Planned |
| Playback while the app server is unreachable | Planned |

Existing and future requirements are tracked separately in [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md). For comparisons with established digital-signage projects and prioritized gaps, see the [landscape analysis](docs/COMPARISON.md). Do not confuse a task's **due date** with when an announcement disappears: a visibility end-time can now hide a notice from the TV without deleting its task record. Recurring tasks and per-display playlists remain unimplemented.

## Quick start

**Requirements:** Python 3.11+ and a modern browser. Windows, Linux and macOS can run the Python application; historical Windows-specific production automation was intentionally excluded.

```bash
git clone https://github.com/ASHRAF-2004/Smart-Display-System.git
cd Smart-Display-System
python -m venv .venv
```

Activate the virtual environment:

```bash
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
```

```bash
python -m pip install -r requirements.txt
python scripts/first_run.py --site-name "My Display" --timezone "Europe/London"
python app.py --port 8787
```

Open **http://127.0.0.1:8787/**. A new instance starts with an empty board, a neutral **YOUR LOGO** placeholder and no preauthorized staff. If you omit `--timezone`, the system uses UTC. You can select any installed IANA timezone; `tzdata` is included for Windows.

### Enable editing with Google

Create a Google OAuth **Web application** client, register `http://127.0.0.1:8787` as an Authorized JavaScript origin, and run:

```bash
python scripts/first_run.py --google-client-id "YOUR_CLIENT_ID.apps.googleusercontent.com" --editor "you@example.com"
```

Use your actual verified Google account address. The browser sends Google's identity credential, the backend verifies it, and the SQLite allowlist controls editing. No Google client secret is required for this popup-based sign-in. Local browser authentication uses the loopback origin; production authentication requires HTTPS.

For a publicly hosted instance, configure a permitted HTTPS origin:

```bash
python scripts/first_run.py --public-origin "https://display.example.com"
```

Serve the loopback-bound Python origin through an HTTPS reverse proxy or tunnel. **Do not expose port 8787 directly to the internet.** Read [Setup](docs/SETUP.md) and [Security](SECURITY.md) before publishing your instance.

## How it works

```mermaid
flowchart LR
  E["Approved editor<br/>Google sign-in"] --> A["Python HTTP API"]
  V["Read-only browsers / TVs"] --> A
  A --> D[("SQLite")]
  A --> M["Validated local media"]
  A --> S["SSE broadcast"]
  S --> V
```

Authenticated changes are checked server-side, written to SQLite, then announced over Server-Sent Events. Clients reconcile their state after reconnecting. Displays stay read-only; no admin login is required on a TV.

See the [architecture map](docs/architecture.mermaid) for selected code owners and dependency paths.

## Multiple screens

By default, a TV shows items assigned to channel `general`. To display another set of announcements on a different screen, open a URL such as:

```text
http://127.0.0.1:8787/?channel=lobby
```

An Editor can set each task's **Screen channel** to `lobby`, `staff-room` or another short lowercase slug. This does not require setting up a separate database or server. The currently selected weekday is still global; independent day/channel schedules are not implemented. Channel selection is a display filter, **not an access-control boundary**, because the public API is readable.

## Scheduled display windows

In the task editor, leave the optional visibility fields empty to display a pending item immediately. Specify a **Show from** time to publish later and/or a **Show until** time to remove it from the TV automatically. These times are separate from the task's completion deadline. The task and its history remain in SQLite.

## Branding without editing source

A new instance includes a placeholder logo. An authorized Editor can upload a logo through the app. The site title can be set with `--site-name` and is stored in private instance configuration, not in tracked HTML. The default visual palette is a starting theme, not an organization identity.

The product's own mark appears only in the browser tab and the **About** window, which also shows the running version. The board never shows it. The files are in the [brand kit](assets/brand/README.md).

Do not reuse any real organization's staff emails, data, tunnel credentials or assets. Configuration, task records and uploads belong in ignored `.data/`.

## Project layout

```text
app.py                  Python HTTP server, SQLite, SSE
security.py             Google identity, sessions, media, deadlines
index.html              Browser UI, TV view and management panels
upgrade.js              Management dialogs and adaptive TV rendering
upgrade.css             Responsive styles and themes
tailwind.config.js      Colours and fonts for the generated stylesheet
scripts/first_run.py    Initial instance setup
scripts/build_icons.py  Rebuilds the icon subset (development only)
assets/tailwind.css     Generated utility styles
assets/icons/, fonts/   Icon subset and text fonts, with licenses
assets/brand/           Product mark, favicon, wordmark, colours
tests/                  Isolated smoke tests
docs/                   Architecture, setup, verification, requirements
.data/                  Created locally; never commit
```

## Security

Public viewers are read-only. Editor requests use validated Google identity, a database allowlist, server-side sessions, secure cookies and CSRF checks. Media is validated and served through controlled endpoints. The application listens on loopback by default. There is **no bundled staff account**.

Report potential vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Contributing

We'd love your help with **Smart Display System**! Open an issue to report a bug or suggest a feature, or send a pull request to improve the code or docs.

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and checks, [testing](docs/testing.md) for verification lanes, and the [architecture map](docs/architecture.mermaid) for selected layers and dependency paths.

## Roadmap

- **Next:** recurring weekday announcements, draft/preview/publish and independent per-screen content.
- **Afterward:** screen playlists, independent per-screen weekday selection, richer searchable history.
- **Longer term:** offline player behavior, device health, media processing and advanced roles.

These are proposals, **not shipped features**. See [requirements](docs/REQUIREMENTS.md).

## License

MIT. See [LICENSE](LICENSE). Project authorship and copyright are separate from the branding configured by each installation.

Bundled third-party files keep their own licenses:

| Files | Source | License |
| --- | --- | --- |
| `assets/tailwind.css` | [Tailwind CSS](https://github.com/tailwindlabs/tailwindcss) 3.4.17 | MIT |
| `assets/icons/` | Subset of [Font Awesome Free](https://fontawesome.com) 6.5.1 | [Icons CC BY 4.0, fonts OFL 1.1, code MIT](assets/icons/LICENSE.txt) |
| `assets/fonts/cairo-*` | [Cairo](https://github.com/Gue3bara/Cairo) | [OFL 1.1](assets/fonts/OFL-Cairo.txt) |
| `assets/fonts/plus-jakarta-sans-*` | [Plus Jakarta Sans](https://github.com/tokotype/PlusJakartaSans) | [OFL 1.1](assets/fonts/OFL-PlusJakartaSans.txt) |
