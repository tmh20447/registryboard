# Changelog

## [1.2.1] - 2026-12-27
### Fixed
- Resetting a forgotten admin password no longer replaces your stores and theme. The setup page now only asks for the new password

### New
- Set the admin password from a terminal: `docker exec -it RegistryBoard python -m app.password`

### Upgrading
Update the container. Your stores, look and settings are kept.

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
