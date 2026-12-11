#!/usr/bin/env python3
"""Stage only immutable private profile configs in an ephemeral runner index."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from portfolio_content import ROOT, PROFILES, load_catalog, profile_config

def stage(source):
    source = Path(source)
    if not source.is_dir() or source.is_symlink():
        raise ValueError("Private profile source is unavailable")
    projects = load_catalog()
    files = sorted(source.glob("*.json"))
    if not files:
        raise ValueError("Private profile inventory is empty")
    records = []
    for file in files:
        if file.is_symlink() or not re.fullmatch(r"[0-9a-f]{32}\.json", file.name):
            raise ValueError("Invalid private profile filename")
        config = json.loads(file.read_text(encoding="utf-8"))
        if config != profile_config(config.get("priority", []), projects) or file.stem != config["id"]:
            raise ValueError("Invalid private profile selection")
        records.append((file.name, config))
    PROFILES.mkdir(parents=True, exist_ok=True)
    if list(PROFILES.glob("*.json")):
        raise ValueError("Profile staging requires an empty inventory")
    for name, config in records:
        (PROFILES / name).write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    subprocess.run(["git", "add", "-f", "--", "content/profiles/*.json"], cwd=ROOT, check=True)
    print(f"Staged {len(records)} validated immutable profiles for deployment only")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    args = parser.parse_args()
    try:
        stage(args.source)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError):
        raise SystemExit("Private profile staging failed; no deployment permitted")
