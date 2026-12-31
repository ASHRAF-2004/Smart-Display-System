# Changelog

Versions follow `0.MAJOR.MINOR`. Git tags identify releases.

## 0.1.1 — 2026-12-31

The page no longer depends on third-party hosts.

- Serve the styles, icons and fonts from the app itself. A screen without internet
  access now looks the same as one with it, and viewers no longer contact the
  Tailwind, cdnjs and Google Fonts servers. Only Google sign-in, which Editors
  need, still loads from Google.
- Accept many simultaneous connections. Several screens loading at the same
  moment could have some of their requests refused.
- Let browsers reuse unchanged static files instead of downloading them again.

## 0.1.0 — 2026-12-31

First numbered version.

- Add a product brand kit in `assets/brand`: mark, favicon, wordmark lockups and
  colour tokens. The board keeps its neutral **YOUR LOGO** placeholder.
- Serve a favicon. Browsers previously requested one and received a 404.
- Add an About window, opened from the footer, in English, Arabic and Malay. It
  shows the version, author, license and a link to the source.
- Report the version from `python app.py --version`, `/api/health` and the
  `Server` header, which wrongly said 1.0.
- Keep the configured site name when the interface language changes, and remove a
  leftover office name from the Arabic and Malay text.
- Fix the **YOUR LOGO** placeholder, which overlapped itself in Arabic and was
  unreadable in the light theme header.
- Close database connections in the tests so they pass on Windows.
