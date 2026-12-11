#!/usr/bin/env python3
"""Local-only static preview of the generated portfolio under its mount."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from build import ROOT, SOURCE, OUTPUT, DEFAULT_MOUNT


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args, root, mount, **kwargs):
        self.root = root
        self.mount = mount
        super().__init__(*args, directory=str(root), **kwargs)

    def translate_path(self, path):
        parsed = urlsplit(path)
        path = unquote(parsed.path)
        if self.mount and not (path == self.mount or path.startswith(self.mount + "/")):
            return str(self.root / "__not_a_portfolio_route__")
        relative = path[len(self.mount):]
        parts = [p for p in relative.split("/") if p]
        if any(p in (".", "..") for p in parts):
            return str(self.root / "__not_a_portfolio_route__")
        candidate = self.root.joinpath(*parts)
        if not relative.endswith("/") and not candidate.is_file():
            html = candidate.with_suffix(".html")
            if html.is_file():
                return str(html)
        return str(candidate)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--mount", default=DEFAULT_MOUNT)
    p.add_argument("--baseline", action="store_true")
    args = p.parse_args()
    root = SOURCE if args.baseline else OUTPUT
    mount = "" if args.baseline else args.mount
    if not (root / "index.html").is_file():
        p.error("Build the site first")
    server = ThreadingHTTPServer(("127.0.0.1", args.port),
                                 partial(Preview, root=root, mount=mount))
    print(f"Preview: http://127.0.0.1:{args.port}{mount}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
