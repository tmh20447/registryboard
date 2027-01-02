# Changelog

## [1.3.2] - 2027-01-01
### New
- **Trusted proxies setting:** behind a reverse proxy, set `TRUSTED_PROXIES` so wrong passwords are counted per visitor instead of for everyone together. Use 1 for one proxy, or 2 for a Cloudflare tunnel in front of Nginx Proxy Manager
- **Setup token:** set `SETUP_TOKEN` and the setup page only opens at `/setup?token=` followed by that value, so a stranger can't claim a new or reset page first

### Fixed
- Guests who mistype their password can no longer lock you out of the admin. The two are counted separately
- Long words and web addresses wrap on phones instead of making the page scroll sideways
- Link previews work in apps that check robots.txt first, and show the large picture in more of them. The page still asks search engines not to list it, unless you allow that
- The browser bar on phones matches the theme's background
- The header logo and Pinterest ideas hold their place while they load, so the page doesn't jump
- Changing a password while other settings are being saved can't undo either change

### Security
- The sign-in cookie is only sent over https when you open the page over https
- Links and pictures that aren't ordinary web addresses are dropped when reading a store
- Malformed admin requests get a clear error instead of a server error

### Upgrading
Update the container. Your stores, look and settings are kept. If the page is behind a reverse proxy, add `TRUSTED_PROXIES` to the container settings. It's in the README.

## [1.3.1] - 2026-12-27
### Fixed
- Signing in with Authentik or another provider now works behind an https reverse proxy without setting a public address. Link previews use https there too. The 1.3.0 fix for this only worked in testing

### Upgrading
Update the container. Your stores, look and settings are kept. If you set `PUBLIC_URL` to get around this, you can clear it.

## [1.3.0] - 2026-12-27
### New
- **17 kinds of registry:** baby, baby sprinkle, adoption, wedding, bridal shower, honeymoon, anniversary, birthday, kid's birthday, graduation, housewarming, holiday, retirement, new pet, classroom, donation drive, or something else
- **Event tab:** pick the kind and press "Use this setup" to fill in wording, a matching look and a fanfare. Add details for guests, like sizes, colors, a teacher's name or drop-off hours
- **Better categories:** gifts are sorted to fit the kind of registry
- **Sign in with Authentik** or any OpenID Connect provider, with a list of who can manage the page and an option to turn the password off
- **Dark mode** for the admin and setup pages
- **More fanfare starting points:** welcome home, honeymoon, anniversary, graduation, housewarming, holiday, retirement, new pet, classroom, donation drive and kid's birthday
- Set the admin password from a terminal: `docker exec -it RegistryBoard python -m app.password`

### Changed
- The date now has words in front of it, such as "Arriving" or "The big day". Change them on the Event tab
- The event, message and buy button settings moved to the Event tab

### Fixed
- Resetting a forgotten admin password no longer replaces your stores and theme
- Link previews and sign-in links use https behind a reverse proxy

### Security
- Updated Pillow, the image library, from 12.0.0 to 13.0.0. This closes 62 known security issues, so updating is recommended

### Upgrading
Update the container. Your stores, look and settings are kept. To use Authentik on an existing install, add the OIDC settings from the README as container variables.

## [1.2.0] - 2026-12-27
### New
- **Mystery guest pop-up:** guests see a silhouette and tap it. It fills with color, and the name appears letter by letter
- **Four original shapes:** Mossling, Teacup otter, Moon moth and Stork. You can also use your own picture: one with a clear background becomes a silhouette, and a regular photo starts out blurred
- **Critter Quest theme:** paw prints, tall grass and framed cards, for a creature-adventure look. That makes 13 themes
- **Mystery guest starting point** on the Fanfare tab sets all of this up in one tap

### Upgrading
Update the container. Your stores, look and settings are kept.

## [1.1.0] - 2026-12-27
### New
- **Fanfare tab:** confetti, balloons, hearts, streamers, fireworks, falling stars or bubbles when the page opens, in three amounts, on every visit or only the first
- **Pop-ups:** a message with your own words, emoji or photo, or a "Boy or girl?" gift box that guests tap to find out
- **Ribbons:** a corner ribbon, a sash or a bow, plus an optional ribbon on every gift
- **Sound:** a trumpet fanfare, chime or music box that plays when a guest taps the pop-up
- **Starting points:** girl, boy, girl reveal, boy reveal, twins, keeping it a surprise, wedding and birthday
- **Background gradients:** 10 presets or your own three colors. Text switches between light and dark to stay readable

### Changed
- The confetti switch on the Branding tab moved to the Fanfare tab. If you had it on, choose Confetti there

### Upgrading
Update the container. Your stores, look and settings are kept.

## [1.0.0] - 2026-12-27
First release.
- Reads Amazon, Walmart and Pinterest with their own readers, and any other store with an automatic one
- CSS selectors, link-only stores and your own gifts for anything it can't read
- 12 themes, 6 layouts, 4 headers, custom colors, fonts and CSS with a live preview
- Monogram maker, logo, emoji and favicon options, and link-preview pictures
- Setup page, admin password, optional guest password, optional proxy sign-in
