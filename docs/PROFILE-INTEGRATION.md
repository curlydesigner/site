# Reusable portfolio integration

Canonical repository: curlydesigner/site. Profile selections are public,
immutable JSON configurations in content/profiles. Use develop for new
profiles. Published application URLs remain under
https://studio.curlydesigner.com/portfolio/p/<id>/, the existing dedicated
here.now mount. The master GitHub Pages website is promoted only after
owner-approved development review.

1. Use the actual verified role requirements and existing project evidence.
2. Run the deterministic recommendation and selection generator described
   in content/README.md; never invent skills, experience or achievements.
3. Commit only the immutable public selection JSON to develop. No changes to
   code, case studies, earlier profiles or unrelated application records.
4. The existing deployment-only GitHub Actions workflow publishes develop.
   Require a successful run for the exact source revision containing that
   selection, the live-verification step, and independent HTTPS readback
   using scripts/portfolio_content.py verify --id <id>.
5. Bind the verified URL, profile identity, ordered slugs, commit, real
   deployment receipt, response SHA-256 and verification timestamp in the
   private job application system. Preserve approved materials and existing
   links. Never invent a successful deployment, run ID or applicant approval.
6. If publication is blocked, verify the generic portfolio and label the
   fallback according to the private application's established policy.

No private application details, employer mappings, tokens or job history
belong in this public repository. Public profile IDs are not access tokens.
No legacy publisher or second repository is required.
