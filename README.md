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

## Build and preview in VS Code

Open the repository folder in VS Code and select **Terminal → New Terminal**.
From the repository root, set up Python dependencies once:

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

Build and validate the development site:

```sh
sh scripts/build-local.sh
```

Start the local server in the same terminal:

```sh
python3 scripts/preview.py --port 8101
```

Open [the local preview](http://127.0.0.1:8101/portfolio/) in your browser.
To view it inside VS Code, open the Command Palette, choose
**Simple Browser: Show**, and paste the preview URL.

### Rebuild after editing

Leave the server running. Open a second terminal in the repository root and run:

```sh
source .venv/bin/activate
sh scripts/build-local.sh
```

Refresh the preview when the build finishes. The server reads the new files
from `dist/` automatically. The build includes files already known to Git.
Use `git add` for new website assets before rebuilding.

Press **Ctrl+C** in the server terminal to stop it. These commands run locally.
