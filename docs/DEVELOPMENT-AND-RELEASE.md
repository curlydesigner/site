# Development and production

This repository supersedes the earlier independent website codebase.
The previous public box branch remains the recovery baseline until the owner
switches GitHub Pages to GitHub Actions and verifies master. Do not delete
historic branches or rewrite history.

| Branch | Hosting | Build and validation arguments |
|---|---|---|
| develop | Existing here.now site quartz-basin-k87p at https://studio.curlydesigner.com/portfolio/ | --development |
| master | GitHub Pages at https://curlydesigner.com/ | --mount '' --origin https://curlydesigner.com |

## Owner setup and cutover

1. In Settings / Pages set Source to GitHub Actions; keep the existing custom
   domain curlydesigner.com and HTTPS enforcement. No DNS change. Keep box.
2. Configure Actions secrets HERENOW_API_KEY (existing here.now account),
   PORTFOLIO_PROFILE_REPOSITORY (owner-designated private data repository)
   and PORTFOLIO_PROFILES_TOKEN (read-only Contents access to that repository).
   Never paste credentials into Git, chat, logs or workflow source.
3. Coordinate a single here.now publisher: retire the previous codebase's
   publication route before enabling new develop publication. Do not overlap.
   Set the repository Actions variable PORTFOLIO_HERENOW_ENABLED to true
   only after that publisher handoff. Run both workflows and verify live
   output. Preserve every issued profile.
4. Keep previous Pages configuration and here.now live version for recovery.
   Only the owner performs settings or privileged operations. Agents never
   execute sudo.

## Routine changes

Fetch both branches. Work on develop, make targeted changes, and run relevant
local tests. Push develop to trigger here.now deployment. The workflow stages
private immutable selections temporarily without committing them, validates
the build, checks the fixed site and retains existing profiles. Development
strips known analytics and marks HTML noindex/nofollow. Anyone with its URL
can view it.

Review the actual here.now revision, navigation, images, affected case studies
and responsive behavior. Report tests and the exact commit. After explicit
owner approval, merge the reviewed develop commit into master normally
(no force-push). The Pages workflow builds the general site without private
profiles and publishes its validated artifact. Verify live bytes and routes.
Keep both branches and synchronize master changes into develop as appropriate.
A Git merge is not a deployment receipt.

## Personalized portfolios

Private configs contain only version, opaque ID and ordered project slugs.
Keep configs and job mappings out of public Git. Existing here.now profile
URLs remain durable even though it is now the development environment.
Phase 1 may append immutable selections only to the private data source.
Trigger the develop workflow after new selections are ready; verify its
exact revision and every intended profile before use. Automatic
cross-repository dispatch and job-hunt receipt compatibility must be
verified separately before unattended publication. Never invent run IDs
or rewrite approved materials. No application URLs under GitHub Pages.

## Failure and recovery

Each workflow publishes only its designated branch. No site initialization
or mount mutation. Inspect runner assignment, configuration and live state
before retrying. A finalize timeout can follow successful publication;
read the exact provider version and compare live bytes. Never create a
second site or infer success from HTTP 200. Keep private evidence in private
operator records, not public Git.
