# Portfolio agent instructions

- Canonical public repository: curlydesigner/site. Develop on develop, deploy
  to the existing https://studio.curlydesigner.com/portfolio/ here.now mount,
  review, and obtain explicit owner approval before merging to master.
  Master deploys https://curlydesigner.com/ using GitHub Pages.
  Read docs/DEVELOPMENT-AND-RELEASE.md first.
- Maintain one static HTML/CSS/JS source, project catalog and shared templates.
  No framework migration or redesign without approval. Preserve image masters,
  quality thresholds, routes, layouts, responsive behavior and interactions.
- This is public Git. Never commit private profile configurations, applicant
  records, credentials, private history, drafts or private handoff records.
  Private selections are staged only in the ephemeral here.now runner.
  Preserve their immutable IDs and existing URLs. Master serves the general
  portfolio only. Do not treat noindex as privacy.
- Preserve here.now site quartz-basin-k87p and its /portfolio mount.
  Never create a replacement site, mutate the Studio root or mounts, or use
  raw-file upload as a workaround.
- Actions are deployment-only: master Pages and develop here.now. No standalone
  CI, scheduled discovery or duplicate publishers.
- Never execute sudo, including wrappers or remote approval panels.
  Give the owner exact administrator commands and verify afterward.
- Do not claim deployment or browser QA without evidence. Record exact
  revision and verification. Reconcile ambiguous finalization before retrying.
