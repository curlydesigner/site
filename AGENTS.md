# Portfolio agent instructions

- Canonical source and public profiles: curlydesigner/site. Work on develop;
  GitHub Actions deploys it to the existing
  https://studio.curlydesigner.com/portfolio/ mount. Review changes there
  and obtain explicit owner approval before promotion to master.
  Master deploys https://curlydesigner.com/ through GitHub Pages.
  Read docs/DEVELOPMENT-AND-RELEASE.md first.
- Maintain one static HTML/CSS/JS source, project catalog and shared templates.
  No framework migration or redesign without approval. Preserve image masters,
  quality thresholds, routes, layouts, responsive behavior and interactions.
- Profiles are public. Commit only immutable validated version-1 selection
  JSON (id and priority slugs) on develop. Never commit applicant/employer
  mappings, posting details, credentials, private history, drafts or private
  handoff records. Preserve every issued profile URL. Phase 1 may append only
  these configs; do not change website code or promote master on its behalf.
- Both builds generate the tracked profiles without any other repository.
  Profile pages retain noindex/no-referrer and omit analytics. Do not treat
  these controls or opaque IDs as privacy. No public website profile index.
- Preserve here.now site quartz-basin-k87p and its /portfolio mount.
  Never create a replacement site, mutate Studio root or mounts, or publish
  through a raw-file workaround or the retired legacy publisher.
- Actions are deployment-only: master Pages and develop here.now. No standalone
  CI, scheduled discovery or duplicate publishers.
- Never execute sudo, including wrappers or remote approval panels.
  Give the owner exact administrator commands and verify afterward.
- Do not claim deployment or browser QA without evidence. Record exact
  revision and verification. Reconcile ambiguous finalization before retrying.
