# RegistryBoard

Every gift registry on one page you host yourself. Paste your share links, pick a look, and send guests one link. They see what's still needed from every store, and gifts drop off after they're bought.

![Themes](docs/screenshots/themes.png)

## Install

**Unraid:** until it's listed in Community Applications, run this in the Unraid terminal, then go to Docker > Add Container and pick **RegistryBoard** from the Template list:

```sh
wget -O /boot/config/plugins/dockerMan/templates-user/my-RegistryBoard.xml https://raw.githubusercontent.com/tmh20447/registryboard/main/templates/registryboard.xml
```

**Docker:**

```sh
docker run -d --name registryboard -p 8385:8080 -v ./data:/data --restart unless-stopped ghcr.io/tmh20447/registryboard:latest
```

Open `http://your-server:8385`. The first visit is a setup page where you choose the admin password, so do that before you put it on the internet. After that, the admin is at `/admin`.

The image is for x86-64 (amd64) and includes its own copy of Chromium. Reading a store uses a few hundred MB of memory for a moment.

## Stores

| Store | How it's read | Drops bought gifts |
|---|---|---|
| Amazon baby registries and lists | Its own reader | Yes |
| Walmart | Its own reader | Yes |
| Pinterest boards | Its own reader, shown as ideas | n/a |
| Everything else | Automatic: finds the gift list in the page or its data | When the store shows purchase counts |

Use the **Test** button when you add a store to see what it finds. If a store reads badly or blocks automatic reading, you can:

- give it CSS selectors for the gift, name, price and so on
- set it to "just link to it", so guests still get a button to that store
- add those gifts yourself on the Gifts tab

If a refresh fails, the last good list stays up. Store pages change, so if one stops working please [open an issue](https://github.com/tmh20447/registryboard/issues) with the store's name. Check that the store's terms allow this kind of use where you live.

## Look and branding

![Admin with live preview](docs/screenshots/admin.png)

![Pop-ups, ribbons and effects](docs/screenshots/fanfare.png)

![Mystery guest](docs/screenshots/mystery.png)

- **Themes:** Heirloom, Nursery, Wildflower, Linen, Midnight, Evergreen, Confetti, Coast, Storybook, Studio, Lullaby, Desert, Critter Quest
- **Layouts:** Cards, Gallery, Shelves, Checklist, Spotlight, Polaroid
- **Headers:** Centered, Banner, Split photo, Cover photo
- **Mark:** a monogram in six styles, your logo, an emoji, or none
- **Favicon:** match the mark, initials, emoji, or your own file. Phone icons and link previews are made for you.
- **Fanfare:** seven effects, corner, sash and bow ribbons, and pop-ups, with starting points for girl, boy, twins and surprise. Two pop-ups hide the answer until a guest taps: a gift box, or a mystery silhouette that turns into a picture and a name. An optional sound plays on that tap.
- **Background:** gradients with presets or your own colors. Text on them adjusts to stay readable.

Custom CSS loads last, so it wins:

```css
:root { --accent: #7a1f3d; --radius: 28px }
.item { box-shadow: 0 8px 30px #0002 }
```

Variables: `--bg --surface --ink --muted --accent --accent-ink --accent2 --line --radius --font-head --font-body`
Classes: `.top .mark .badge .stores .filters .group .items .item .pic .body .buy .tag .ideas .ribbon .popup`

## Settings

| Variable | Default | What it does |
|---|---|---|
| `REGISTRY_URLS` | | Links to fill in on the setup page |
| `PROXY_SECRET` | | Lets a sign-in proxy such as Authentik open the admin. The proxy sends this in `X-RegistryBoard-Proxy` plus `X-authentik-username` |
| `PROXY_USER_HEADER` | `X-authentik-username` | Change the user header for other proxies |
| `PUID` / `PGID` | `99` / `100` | Who owns the data folder |
| `TZ` | `UTC` | Time zone for the countdown |
| `DEMO` | | `1` shows sample gifts until you add a store |

Forgot the admin password? Stop the container, open `config.json` in the data folder, change the `"admin"` value to `""`, and start it again. The setup page comes back with your stores and look kept.

Back up the data folder to keep everything.

## Development

```sh
pip install -r requirements.txt pytest && playwright install chromium
DEMO=1 DATA_DIR=./data python -m app.main     # http://localhost:8080
python -m app.scrape https://your-registry-link   # try one link
python -m pytest
```

Built with AI assistance (Claude). MIT licensed. Fonts are under the SIL Open Font License, see [app/static/fonts/LICENSE.md](app/static/fonts/LICENSE.md). Store names belong to their owners, and this project isn't affiliated with any of them.
