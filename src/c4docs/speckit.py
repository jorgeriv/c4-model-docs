"""Thin optional adapter for explicit Spec Kit plan-to-proposal workflows."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from . import core


def architecture_impact(plan: str) -> str | None:
    match = re.search(r"^## Architecture impact\s*$([\s\S]*?)(?=^##\s|\Z)", plan, re.MULTILINE)
    if not match:
        return None
    impact = re.search(r"^Impact:\s*(.+?)\s*$", match.group(1), re.MULTILINE)
    return impact.group(1).strip() if impact else None


def plan_title(plan: str) -> str:
    match = re.search(r"^#\s+(.+?)\s*$", plan, re.MULTILINE)
    return match.group(1).strip() if match else "Architecture change"


def propose_from_plan(project: str, plan_file: str, proposal_id: str, title: str | None = None) -> dict[str, object]:
    path = Path(plan_file)
    text = path.read_text()
    impact = architecture_impact(text)
    if impact is None or impact.lower() == "none":
        return {"created": False, "reason": "Architecture impact is None or absent."}
    proposal = core.propose(project, proposal_id, title or plan_title(text))
    relative = Path(proposal["path"]).resolve().relative_to(Path(project).resolve())
    link = f"\nC4 proposal: `{relative.as_posix()}/proposal.md`\n"
    if link.strip() not in text:
        path.write_text(text.rstrip() + "\n" + link)
    return {"created": True, "impact": impact, **proposal}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="c4docs-speckit-propose")
    parser.add_argument("--project", default=".")
    parser.add_argument("--plan", required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--title")
    args = parser.parse_args(argv)
    try:
        result = propose_from_plan(args.project, args.plan, args.id, args.title)
    except core.C4DocsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
