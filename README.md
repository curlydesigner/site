# Curly Designer portfolio

One maintained codebase, two deployment environments:

| Branch | Environment | Website |
|---|---|---|
| master | Production, GitHub Pages | https://curlydesigner.com/ |
| develop | Forward development, here.now | https://studio.curlydesigner.com/portfolio/ |

Static source: site/. Canonical metadata: content/projects.json. Public reusable
profiles: content/profiles/. Shared
rendering: scripts/portfolio_content.py. Preserve original image masters
and optimize public output only. Do not commit dist/ or duplicate the old
root-level website.

Read [agent instructions](AGENTS.md), [development and release guide](docs/DEVELOPMENT-AND-RELEASE.md)
and [content editing guide](content/README.md).

Both builds use the profiles tracked in this repository. No private repository dependency.
