> Historical migration/QA evidence. Deployment instructions below are superseded by [DEVELOPMENT-AND-RELEASE.md](DEVELOPMENT-AND-RELEASE.md).

# Portfolio migration QA and deployment gates

## Verified source and build

- GitHub main contains the exact-source import (7116a0c0279517fe1d699961dee1b08c2f46500b) and the mount-aware build (8fad9c9534df2b42eb1a1f2cb45edc603ec1139b). The original site tree is 81a8e6742dac1901f225321bc8a1b3368141c4e6.
- 826 public files, 96 HTML files, 2,267 local references, 15 catalog entries, zero static link-validation issues. All 676 included binary/media files and all seven CSS files are byte-identical to source.

## Browser verification

Native Chromium can render a data URL but times out navigating to the local preview. Native Firefox 148.0.2 successfully loaded the local original and mount-aware build. The initial CLI screenshots captured the loading overlay and are not accepted as visual evidence. Subsequent Firefox WebDriver BiDi screenshots waited for document completion, loaded fonts and the hidden preloader.

Verified representative viewport screenshots (December 10, 2026; original versus mount-aware build):

| Page | 1440px | 768px | 390px |
|---|---|---|---|
| Home | Near-identical (3 x 4 pixel bounding box) | Identical | Identical |
| Portfolio archive | Identical | Identical | Identical after synchronizing hero animation |
| WBD HUD case study | Identical | Identical | Identical |

All 18 captures completed with the preloader hidden. Headings, navigation state, scroll width and project-card counts matched; zero broken visible images. The initial mobile archive difference was confined to animated hero layers. Pausing both versions at the same animation time in the QA session (not in production code) produced identical pixels.

Interaction testing discovered a genuine migration bug: archive filter logic used root-relative href strings as project slugs. Mounted paths changed those slugs. The build now extracts the last path segment without modifying original source. All seven original archive filters returned exactly the same project IDs after this fix. Case-study section links and all 15 switcher projects matched; switching projects, opening and closing the project switcher and mobile menu, and following archive cards worked.

The old search trigger is absent at runtime on BOTH versions because the original global menu replaces the case-study header; this pre-existing behavior is intentionally preserved. See browser-qa-baseline.json for recorded evidence. These checks cover representative viewports and selected interactions, not all pages, every scroll position or animation. Local QA evidence is in the original Pi migration work directory. Run python3 tests/test_build.py for targeted deterministic regression checks.

## Independent here.now deployment

The authenticated Home AI here.now site listing confirms the existing Studio site (lunar-warden-7dsz). The portfolio is a separate repository and must use its own dedicated site slug. Never publish the portfolio bundle over the Studio slug.

Official here.now docs: https://here.now/docs#mounts and https://here.now/docs#primary-domain. The native API supports mounting a site under a custom-domain path and selecting that mount as its primary URL. A dedicated account-authenticated site can accommodate the current file count and bundle size within documented per-site limits; available account storage must still be checked.

Deployment remains gated:
1. Complete visual and behavioral parity verification and audit the public asset scope.
2. Confirm studio.curlydesigner.com domain ownership and the existing root mount using the authorized here.now account. Check that the portfolio path is vacant. Do not replace Studio's root mount.
3. Use an approved credential-isolated publisher with a dedicated persisted portfolio slug, never the Studio slug. Home AI currently does not list portfolio as an allowed registered publish source. The GitHub repository's deployment-secret listing returned HTTP 403; key availability is unknown, not confirmed absent. Do not expose or retrieve a raw API key to work around this restriction.
4. Use the official publisher, upload the validated dist/ bundle, set the native custom-domain mount to portfolio and make that exact mount primary (so the slug URL redirects to the correct path).
5. Read back the actual live version and mount. Verify original Studio homepage, mounted homepage, assets, archive, case-study redirects and primary-domain behavior. Stop if any mount collision or unexpected site identity is found.
6. Preserve the existing original curlydesigner.com site until the migration is accepted.

No DNS, hosting or production changes were made. No automated deployment has been enabled.

## Manual deployment and first initialization

The single deployment workflow uses the pinned official publisher and the repository's HERENOW_API_KEY Actions secret. Do not expose the key in chat, logs, or source.

First deployment: manually dispatch Deploy portfolio to here.now on main with initialize=true. The workflow checks the existing Studio root mount and requires the portfolio path to be vacant or already bound to the persisted dedicated portfolio slug. It builds and validates the public distribution, publishes a new account-owned permanent site only if no identity is recorded, and persists its slug in .herenow/site-slug before creating the portfolio mount. The root mount is never modified. It sets the new site's primary domain only if unset; another existing primary domain is not overwritten.

After initialization, use initialize=false for normal deployments. Never recreate or substitute the site slug. If initialization fails after a publish was attempted, inspect the here.now account and workflow receipt before retrying; recover the original dedicated slug rather than create duplicate sites. The workflow intentionally does not automatically retry a site creation or delete an existing site or mount.

The post-publish checks verify the exact Studio and portfolio mount identities, five live build files, primary URL redirect, and Studio homepage availability. Static build tests and mocked hosting safeguard tests run before every publication. At the initial deployment milestone there was no automatic push trigger; see the later tailored-profile update below. There is no standalone CI workflow.

The source repository is public; the bundle contains only files derived from that pinned source after explicit exclusions of local drafts, backup HTML, development tools and dotfiles. No job records or credentials are included. Representative screenshots and interactions were verified; exhaustive full-page/all-study and cross-browser comparisons remain a separate QA task.

## Deployment image optimization

The original migration bundle was 710,318,716 bytes in 826 files. The optimized build measured 292,730,656 bytes in 453 files: 373 unreferenced images excluded (326,201,329 bytes), 167 lossless WebP conversions and 29 high-quality photo conversions (91,387,281 bytes of image conversion savings). The source tree remains identical. See asset-optimization-baseline.json.

The build preserves image dimensions, color profile and transparency; lossless images are checked pixel-for-pixel and photos must score at least 42 dB PSNR at quality 95. Original images that cannot meet the checks or produce a worthwhile reduction stay unchanged. Dynamic slides, animations and videos are retained; unused candidates are not deleted from Git. Static validation independently checks conversion fidelity, retained raster hashes, image inventory and local URLs.

The previous publisher failed without exposing a diagnostic. The pinned official publisher supplies its pretty-printed manifest as one curl argument; the original manifest was approximately 189 KB, while the optimized manifest is approximately 100 KB. A Linux single-argument size limit is a plausible explanation, not a verified root cause of the earlier failed run. The smaller manifest and sanitized publisher failure-stage/status logging address this risk without printing credentials or signed upload URLs. Hosting account limits and production publication must still be checked at runtime.

Native Firefox QA: all nine representative desktop/tablet/mobile comparisons retained matching headings, navigation, width and card counts with zero broken visible images. Eight captures were pixel-identical; desktop home RGB MAE was 0.01334/255. All 15 published case studies loaded their DOM images, all 17 dynamic BlackBerry slides loaded through the actual slideshow controls, and no mounted HTTP errors were observed. This does not assert exhaustive full-page visual parity. The result is recorded in asset-optimization-baseline.json.

## Agent-friendly catalog and tailored-profile verification

A full optimized build with one temporary tailored profile generated 454 public
files (292,766,896 bytes). All 453 files from the preceding optimized build had
identical SHA-256 hashes. The only additional file was a 36,240-byte profile
HTML page; no media was copied or re-encoded differently.

The original catalog, homepage and both archive layouts are generated from one
editable catalog and shared card template, byte-for-byte identical to the
archived inputs before mount and asset transformations. The test profile
prioritized three existing projects and retained all fifteen. Static checks
passed for 97 HTML files, 2,328 local references, 15 projects and one profile.
Native Firefox desktop/mobile checks passed for ordered cards, image loading,
privacy markers, category filtering, canonical case-study navigation and the
unchanged default order. The mounted preview had no HTTP errors.

The temporary profile was not committed or published; the default build was
restored after the comparison. See profile-refactor-qa.json for evidence.

The existing deployment workflow now additionally triggers when profile JSON
configurations change on main. A pre-publish here.now live-manifest check
protects existing profile URLs; post-publish checks compare every profile
page to its generated bytes. Initialization remains manual and ordinary
code/content changes are dispatched manually. The job-hunt integration
contract is in PROFILE-INTEGRATION.md; the live job-hunt workflow has not
yet been modified. The new automatic profile deployment path and authenticated
retention guard still require a real profile publication to verify end to end.
