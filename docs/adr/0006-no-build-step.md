# 0006. No framework or build step for the site

Status: Accepted. Recorded 4 December 2026; re-confirmed for the portfolio redesign the same day.

## Context

The site is a handful of pages. It is served under a strict content policy: `default-src 'none'`, scripts and
styles from the same origin only, no inline code, no web fonts.

## Decision

Hand-written HTML, one stylesheet and two small scripts. No framework, bundler or package install for the site.
Every page works without JavaScript; scripts only add interactivity (the explorer keyboard controls, the system
map, live status).

## Consequences

- Nothing to compile, patch or audit for the site, and the content policy stays simple.
- What is in the repository is exactly what is served, so a reviewer can read it directly.
- More repeated markup (navigation, footer) as pages grow.
- Asset names are not fingerprinted, so assets are cached for five minutes and every publish invalidates `/*`.

## Rejected

- **A static site generator or React.** Templates and components would remove the repetition, but add a build,
  a dependency tree to keep patched and, for React, client rendering a static page does not need. The container
  project does use React, where the interface is genuinely interactive and live.
