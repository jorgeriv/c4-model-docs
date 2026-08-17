from __future__ import annotations

import argparse
import json
import sys

from . import core


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="c4docs", description="Evidence-backed C4 documentation")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("init", "status"):
        cmd = sub.add_parser(name); cmd.add_argument("--project", default=".")
    cmd = sub.add_parser("document-current"); cmd.add_argument("--project", default="."); cmd.add_argument("--evidence", required=True)
    cmd = sub.add_parser("propose"); cmd.add_argument("--project", default="."); cmd.add_argument("--id", required=True); cmd.add_argument("--title", required=True)
    for name in ("validate", "render"):
        cmd = sub.add_parser(name); cmd.add_argument("--project", default="."); cmd.add_argument("--proposal")
    cmd = sub.add_parser("serve"); cmd.add_argument("--project", default="."); cmd.add_argument("--port", type=int, default=8080)
    cmd = sub.add_parser("reconcile"); cmd.add_argument("--project", default="."); cmd.add_argument("--proposal", required=True); cmd.add_argument("--status", required=True); cmd.add_argument("--evidence", required=True); cmd.add_argument("--workspace")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "init": result = core.init(args.project)
        elif args.command == "status": result = core.status(args.project)
        elif args.command == "document-current": result = core.document_current(args.project, args.evidence)
        elif args.command == "propose": result = core.propose(args.project, args.id, args.title)
        elif args.command == "validate": result = core.validate(args.project, args.proposal)
        elif args.command == "render": result = core.render(args.project, args.proposal)
        elif args.command == "serve": result = core.serve(args.project, args.port)
        elif args.command == "reconcile": result = core.reconcile(args.project, args.proposal, args.status, args.evidence, args.workspace)
        else: raise AssertionError(args.command)
    except core.C4DocsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
