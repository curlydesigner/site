# Agent-editable portfolio content

The portfolio uses a single canonical catalog in projects.json. The original
site/ tree is the preserved migration baseline and supplies the page layouts,
case studies, styles, scripts and full-resolution assets.

## Change one project

- Find its stable slug in projects.json.
- title, category, description, image, imageAlt: existing shared project
  metadata, exported to the public project-navigation catalog.
- cardOrganization, cardTitle and cardKeywords supply the Portfolio caption.
  Use three short keywords. Use categories, platforms and industries for filtering. Each accepts multiple IDs defined in site/assets/js/work-filters.js.
- featured: whether the project appears on the homepage.
- Array order: default portfolio order.
- evidence: skill IDs and short, exact quotations from that project's own
  published case study. Every quotation is checked during the build; it is not
  a license to infer additional experience, metrics, titles or skills.
- Edit the actual published case-study HTML only when an intentional content
  change is requested. Keep its existing slug and compatibility routes.
- The shared templates/project-card.html controls card markup. Do not edit
  duplicate grid blocks in site/index.html or either archive layout to change
  project content: the build replaces those blocks from the catalog.

The archive layouts and public profiles share the same card template.
Changes to captions leave the public navigation JSON and filter categories
unchanged. The homepage uses its own featured tile template.

## Tailor a portfolio for a job

Run from the repository root:

    python3 scripts/portfolio_content.py skills
    python3 scripts/portfolio_content.py recommend --require enterprise:5 --require design-systems:3 --require accessibility:3 --require journey-mapping:2

Map the verified position requirements to supported skill IDs. Weights range
from 1 to 10 (default 1); agents must choose weights from the actual posting,
not invented requirements. Recommendations select up to four existing
projects by weighted evidence coverage, with stable catalog-order ties.
Unmatched requirements are explicitly reported; unsupported skills are
never manufactured. A recommendation is not a published profile.

Review the recommendation and create a profile using the selected slugs
in their desired order, for example:

    python3 scripts/portfolio_content.py create --project design-guidelines --project customer-satisfaction-kiosk --project colour-accessibility

Create or reuse content/profiles/<id>.json on develop. Commit only the validated public-safe configuration. Its immutable ID
is derived from the ordered selection. Identical selections reuse a URL.
The public page at /portfolio/p/<id>/ contains the same portfolio archive
design and all existing projects, with the selected cards first. Each card
links to its existing canonical case study. No media is duplicated for a
profile. The default homepage, archive and case studies are not personalized.

Only the version, opaque selection ID and ordered project slugs belong in
the profile config. Keep employer names, posting IDs, job descriptions,
requirements, scores, notes, resume data and application state in the
private job-hunt system. Profiles and their configuration files are public. Pages are marked noindex;
they are NOT password-protected or confidential. Profile pages omit the
inherited analytics snippet and suppress referrers. No website index of profile URLs is generated; Git exposes the configuration IDs. The opaque ID is not an access-control token.

## Build and publish

Both environments build the tracked profile configurations directly from this
repository. Develop publishes to the existing here.now mount; master publishes
to GitHub Pages. The generic homepage, archive and all case studies remain
unchanged. Profile pages retain the existing noindex/no-referrer and no
analytics policy. Phase 1 may append only immutable selections on develop.
Verify the exact here.now URL before private application handoff; never
publish applicant or job mappings to this public repository.
See ../docs/DEVELOPMENT-AND-RELEASE.md and ../docs/PROFILE-INTEGRATION.md.
