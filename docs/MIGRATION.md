> Historical migration/QA evidence. Deployment instructions below are superseded by [DEVELOPMENT-AND-RELEASE.md](DEVELOPMENT-AND-RELEASE.md).

# Migration and refactoring sequence

1. Verify and import the exact box revision and all tracked files. No visual changes.
2. Audit public assets/routes and exclude development-only files, backups and private drafts from the eventual deploy bundle.
3. Capture baseline screenshots and interaction behavior on desktop, tablet and mobile.
4. Build for the intended /portfolio/ mount, preserving original markup, CSS, media and behavior. The original homepage maps to the mount root; preserve the existing portfolio archive as a distinct route.
5. Validate links, assets, fragments, redirects, responsive layouts and animations. Compare with the original live site. Verify the here.now custom-host/path mechanism and Studio isolation before deploying.
6. Refactor incrementally: shared sections/templates, content metadata and evidence index, deterministic profile configuration, stable application URLs, then v-job-hunt materials integration.
7. Preserve previous submitted links and keep job records private.

## Baseline evidence and implementation decisions

- On December 10, 2026, all 21 sampled live HTML pages (homepage, About, Resume, Teaching, both archive entry files and all 15 published case studies) matched the pinned source Git blob hashes. See `live-baseline.json`. This is byte identity of HTML, not browser screenshot or behavior parity.
- The existing `assets/data/portfolio-projects.json` contains 15 unique project slugs. All 15 have tracked thumbnail, root wrapper, clean-route wrapper and canonical case-study files in the pinned tree. Extend this catalog rather than introduce a competing project list.
- Reuse `tools/audit-internal-links.js` and `tools/sync-portfolio-route.js` where compatible; verify their assumptions after importing under site/.
- here.now documents native custom-domain subpath mounts (https://here.now/docs#mounts). Use a dedicated site for the portfolio; no combined Studio build. The intended mount path is portfolio, with the source homepage at its root and original archive at the distinct nested route /portfolio/portfolio/. Audit root-relative HTML, CSS, JavaScript, metadata and redirects as well as menu active-state checks before rewriting paths. Verify actual hosting account ownership and domain mount before publication.

Historical pre-import checkpoint: live HTML baseline and catalog inventory were verified before source import, hosting setup, and deployment.

## Mount build implementation

The imported site tree is exactly 81a8e6742dac1901f225321bc8a1b3368141c4e6 (849 tracked files). The generated distribution contains 826 files after excluding development, backup, dotfile and local-only draft artifacts. Static validation passed: 96 HTML files, 2,267 local references and 15 catalog projects. All 676 included binary/media files matched the source by SHA-256. The four adjusted navigation, overlay and search JavaScript files passed Node syntax checks.

The original clean /portfolio URL serves portfolio.html; /portfolio/ serves portfolio/index.html. They differ in footer copy. Explicit archive navigation now targets /portfolio/portfolio.html, while the nested directory variant is retained. The homepage is at the intended /portfolio/ mount.

Historical first-preview checkpoint: direct local HTTP checks succeeded; Chromium navigation timed out. Later native Firefox checks succeeded and the independent mount was deployed. See QA-AND-DEPLOYMENT.md for the later verified results.

## Current content refactoring

The independent here.now site quartz-basin-k87p is deployed at
https://studio.curlydesigner.com/portfolio/. The canonical project catalog has
moved to content/projects.json, extending the original catalog rather than
maintaining two active project lists. The original JSON under site/ is the
archived baseline. The homepage, both archive variants and public navigation
catalog are generated using a single shared card template without changing
their original bytes before the existing mount and image transformations.

Tailored profiles preserve all existing case studies and prioritize selected
projects using evidence checked against their published source. The immutable
profile configuration contains only ordered slugs and a content-derived ID.
Profiles are generated in the same distribution; the here.now site and shared
media are reused. The deployment-only workflow verifies retention of prior
profile paths and live content. Job-hunt workflow integration is a separate
step described in PROFILE-INTEGRATION.md.
