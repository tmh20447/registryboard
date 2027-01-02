# RegistryBoard

Every gift registry on one page you host yourself, for babies, weddings, birthdays, pets, classrooms, donation drives and more. Paste your share links, pick a look, and send guests one link. They see what's still needed from every store, and gifts drop off after they're bought.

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

## Not just for babies

Tell it what the registry is for and it fills in the wording, a matching look, the details guests want to know, and categories that fit. There are 17 kinds, and you can change every part of them.

![Classroom, new pet, honeymoon and donation drive pages](docs/screenshots/occasions.png)

| Kind | Details you can show guests | Starts with |
|---|---|---|
| 🍼 **Baby** | Parents, Nursery, Diapers | Nursery, Cards |
| 🌧️ **Baby sprinkle** | Parents, Already have, Diapers | Lullaby, Checklist |
| 💛 **Adoption** | Welcoming, Age, Sizes, Loves | Wildflower, Cards |
| 💍 **Wedding** | Couple, Venue, Colors | Linen, Spotlight |
| 👰 **Bridal shower** | Celebrating, Hosted by, Colors | Wildflower, Cards |
| 🌴 **Honeymoon** | Couple, Going to, On the list | Coast, Gallery |
| 🥂 **Anniversary** | Couple, Years, Colors | Heirloom, Cards |
| 🎂 **Birthday** | Birthday person, Turning, Sizes, Loves | Confetti, Cards |
| 🎈 **Kid's birthday** | Birthday kid, Turning, Sizes, Loves, Please skip | Confetti, Polaroid |
| 🎓 **Graduation** | Graduate, School, What's next, Colors | Studio, Cards |
| 🏡 **Housewarming** | Hosts, Our style, Colors | Evergreen, Cards |
| 🎁 **Holiday** | For, Sizes, Loves, Spending limit | Evergreen, Checklist |
| ⛳ **Retirement** | Celebrating, Years of work, What's next | Coast, Cards |
| 🐾 **New pet** | Name, Breed, Age, Food and allergies | Critter Quest, Polaroid |
| 🍎 **Classroom** | Teacher, Grade, School, Students | Storybook, Checklist |
| 🤝 **Donation drive** | Organization, Drop off, Questions, Needed most | Desert, Checklist |
| 🎁 **Something else** | For, Loves | Nursery, Cards |

Every kind can also show where to send gifts. Gifts sort themselves into fitting categories: leashes and beds for a pet, pencils and tissues for a classroom, canned food and toiletries for a donation drive.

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
- **Dark mode:** the admin follows your device, or pick light or dark at the top.
- **Fanfare:** seven effects, corner, sash and bow ribbons, and pop-ups, with starting points for girl, boy, twins and surprise. Two pop-ups hide the answer until a guest taps: a gift box, or a mystery silhouette that turns into a picture and a name. An optional sound plays on that tap.
- **Background:** gradients with presets or your own colors. Text on them adjusts to stay readable.

Custom CSS loads last, so it wins:

```css
:root { --accent: #7a1f3d; --radius: 28px }
.item { box-shadow: 0 8px 30px #0002 }
```

Variables: `--bg --surface --ink --muted --accent --accent-ink --accent2 --line --radius --font-head --font-body`
Classes: `.top .mark .badge .stores .filters .group .items .item .pic .body .buy .tag .ideas .ribbon .popup`

## Sign in with Authentik

The admin can use Authentik, or any other OpenID Connect provider such as Authelia, Keycloak or Pocket ID, instead of its own password. Guests never need an account.

1. In Authentik, go to **Applications > Applications > Create with provider** and choose **OAuth2/OpenID Provider**.
2. Set **Client type** to **Public**. RegistryBoard uses PKCE, so there's no secret to copy. Confidential works too.
3. Add a **strict** redirect URI for each address you open the admin from:
   - `http://your-server:8385/auth/callback`
   - `https://gifts.example.com/auth/callback`
4. Pick a **signing key**, save, and copy the **Client ID**.
5. Fill in the container settings:

| Setting | Example |
|---|---|
| `OIDC_ISSUER` | `https://auth.example.com/application/o/registryboard/` |
| `OIDC_CLIENT_ID` | the Client ID from step 4 |
| `OIDC_ADMINS` | `yourname` or `group:Family`, separated by commas |

Only people listed in `OIDC_ADMINS` can manage the registry. A username, a verified email address or `group:Name` all work. If you leave it empty, nobody gets in that way, and the sign-in page shows the name to add.

Optional: `OIDC_ONLY=true` turns the admin password off, `OIDC_NAME` changes the button text, `OIDC_CLIENT_SECRET` is for confidential clients, and `PUBLIC_URL` sets the address if your proxy doesn't send `X-Forwarded-Proto`.

## Settings

| Variable | Default | What it does |
|---|---|---|
| `REGISTRY_URLS` | | Links to fill in on the setup page |
| `OIDC_...` | | Sign in with Authentik or another provider, see above |
| `PROXY_SECRET` | | For forward-auth proxies instead of the login above. Lets a sign-in proxy such as Authentik open the admin. The proxy sends this in `X-RegistryBoard-Proxy` plus `X-authentik-username` |
| `PROXY_USER_HEADER` | `X-authentik-username` | Change the user header for other proxies |
| `TRUSTED_PROXIES` | `0` | How many reverse proxies guests come through, see below |
| `SETUP_TOKEN` | | If set, the setup page only opens at `/setup?token=` followed by this value, so a stranger can't claim a new or reset page first |
| `PUID` / `PGID` | `99` / `100` | Who owns the data folder |
| `TZ` | `UTC` | Time zone for the countdown |
| `DEMO` | | `1` shows sample gifts until you add a store |

**Behind a reverse proxy:** ten wrong passwords lock that address out for 15 minutes. Without `TRUSTED_PROXIES`, every visitor seems to come from the proxy and shares one count. Set it to the number of proxies that add to `X-Forwarded-For`: `1` for Nginx Proxy Manager, Caddy or Traefik alone, `2` for a Cloudflare tunnel that goes through one of those. Leave it at `0` if people open the container's port directly, because they could then fake their address.

Forgot the admin password? Set a new one from the Unraid terminal. Nothing else changes:

```sh
docker exec -it RegistryBoard python -m app.password
```

Back up the data folder to keep everything.

## Development

```sh
pip install -r requirements.txt pytest && playwright install chromium
DEMO=1 DATA_DIR=./data python -m app.main     # http://localhost:8080
python -m app.scrape https://your-registry-link   # try one link
python -m pytest
```

Built with AI assistance (Claude). MIT licensed. Fonts are under the SIL Open Font License, see [app/static/fonts/LICENSE.md](app/static/fonts/LICENSE.md). Store names belong to their owners, and this project isn't affiliated with any of them.
