# Development and production

| Branch | Hosting | Build and validation arguments |
|---|---|---|
| develop | Existing here.now site quartz-basin-k87p at https://studio.curlydesigner.com/portfolio/ | --development |
| master | GitHub Pages at https://curlydesigner.com/ | --mount '' --origin https://curlydesigner.com |

The entire maintained website and public reusable profile inventory live in
this repository. No other repository, cross-repository profile credential,
or private profile checkout is needed. Keep the historical box branch as the
recovery baseline; do not rewrite Git history.

## Owner setup and cutover

1. In Settings / Pages set Source to GitHub Actions; keep the existing custom
   domain curlydesigner.com and HTTPS enforcement. No DNS change.
2. Configure only the Actions secret HERENOW_API_KEY for the existing here.now
   account. Never paste credentials into Git, chat, logs or workflow source.
   Remove obsolete profile repository/token secrets if previously configured.
3. Only the develop workflow may update the existing here.now mount. The
   earlier portfolio repository and local MCP publication paths are retired.
   No parallel publishers, new sites or raw uploads. Run both workflows
   and require actual live verification before declaring cutover complete.
4. Keep previous deployed versions available for recovery. Only the owner
   performs settings or privileged operations. Agents never execute sudo.

## Routine changes

Fetch both branches. Work on develop, make targeted changes, and run relevant
local tests. Push develop to trigger here.now deployment. The workflow builds
tracked files, validates profile retention, checks the fixed site, and
verifies the exact manifest and representative live pages including every
profile. Development strips known analytics and marks HTML noindex/nofollow.
Anyone with a URL can view it.

Review the actual here.now revision, navigation, images, affected case studies
and responsive behavior. Report tests and the exact commit. After explicit
owner approval, merge reviewed develop into master normally (no force-push).
The Pages workflow builds the same code and tracked public profiles and
publishes its validated artifact. It retains the generic homepage and verifies
live bytes, including all profile routes. Synchronize master changes into
develop as appropriate. A Git merge is not a deployment receipt.

## Personalized portfolios

All configs contain only version, opaque ID and ordered project slugs; they
are public in Git. Keep job/applicant mappings and private application records
outside this repository. Existing here.now profile URLs remain durable and
are the application-link target. Phase 1 may append immutable selections on
develop using the existing writer and material gates. It must never edit
existing profiles, change website code or merge into master. Both builds
generate profile pages without cross-repository staging. No website index
of profiles is generated. See PROFILE-INTEGRATION.md. Use the existing
verified generic fallback if an exact tailored publication is unavailable.

## Failure and recovery

Each workflow publishes only its designated branch. No site initialization
or mount mutation. Inspect runner assignment, configuration and live state
before retrying. A finalize timeout can follow successful publication;
read the exact provider version and compare live bytes. Never create a
second site or infer success from HTTP 200. Keep private evidence in private
operator records, not public Git.

Historical QA evidence is retained in this directory. The older migration
and QA notes describe previous deployments, not the current release process.
