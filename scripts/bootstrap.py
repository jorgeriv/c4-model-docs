#!/usr/bin/env python3
"""Install the bundled Codex skill and initialize a Git project safely."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_skill(source: Path, target: Path) -> dict[str, list[str]]:
    manifest_path = target / ".c4docs-install.json"
    old = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"files": {}}
    copied, preserved = [], []
    files: dict[str, str] = {}
    for item in source.rglob("*"):
        if not item.is_file():
            continue
        rel = item.relative_to(source)
        destination = target / rel
        previous = old.get("files", {}).get(str(rel))
        installed_hash = previous.get("installed_sha256") if isinstance(previous, dict) else previous
        source_hash = digest(item)
        if destination.exists() and (installed_hash is None or digest(destination) != installed_hash):
            preserved.append(str(rel))
            files[str(rel)] = {
                "installed_sha256": installed_hash or digest(destination),
                "source_sha256": source_hash,
            }
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(item, destination)
        copied.append(str(rel))
        files[str(rel)] = {
            "installed_sha256": digest(destination),
            "source_sha256": source_hash,
        }
    manifest_path.write_text(json.dumps({"files": files}, indent=2, sort_keys=True) + "\n")
    return {"copied": copied, "preserved": preserved}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True)
    parser.add_argument("--skill-dir", default=str(Path.home() / ".codex" / "skills"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "src"))
    from c4docs.core import C4DocsError, init

    skill = copy_skill(root / "skills" / "c4-architecture", Path(args.skill_dir) / "c4-architecture")
    try:
        project = init(args.project)
    except C4DocsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"skill": skill, "project": project}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
