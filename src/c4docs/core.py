from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .templates import CURRENT_WORKSPACE, EVIDENCE_SCHEMA, PROPOSAL_DELTA, PROPOSAL_MARKDOWN

IMAGE = "structurizr/structurizr:2026.06.28-playwright"
MANAGED = [
    "architecture/current/workspace.dsl",
    "architecture/current/evidence.json",
    "architecture/current/docs/README.md",
    "architecture/current/adrs/README.md",
]


class C4DocsError(RuntimeError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _run(args: list[str], cwd: Path) -> str:
    try:
        result = subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)
    except FileNotFoundError as exc:
        raise C4DocsError(f"Required command not found: {args[0]}") from exc
    except subprocess.CalledProcessError as exc:
        message = (exc.stderr or exc.stdout or "command failed").strip()
        raise C4DocsError(message) from exc
    return result.stdout.strip()


def git(project: Path, *args: str) -> str:
    return _run(["git", *args], project)


def project_root(path: str | Path) -> Path:
    root = Path(path).resolve()
    if not (root / ".git").exists():
        raise C4DocsError(f"{root} is not a Git repository; c4docs requires Git.")
    return root


def config_path(project: Path) -> Path:
    return project / ".c4docs" / "config.json"


def load_config(project: Path) -> dict[str, Any]:
    path = config_path(project)
    if not path.exists():
        raise C4DocsError("c4docs is not initialized; run `c4docs init` first.")
    return json.loads(path.read_text())


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def managed_manifest(project: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for rel in MANAGED:
        file = project / rel
        if file.exists():
            result[rel] = _sha256(file.read_bytes())
    return result


def init(project_arg: str | Path) -> dict[str, Any]:
    project = project_root(project_arg)
    state = project / ".c4docs"
    if config_path(project).exists():
        return {"initialized": False, "message": "c4docs is already initialized", "project": str(project)}
    current = project / "architecture" / "current"
    (current / "docs").mkdir(parents=True, exist_ok=True)
    (current / "adrs").mkdir(parents=True, exist_ok=True)
    (project / "architecture" / "proposals").mkdir(parents=True, exist_ok=True)
    files = {
        current / "workspace.dsl": CURRENT_WORKSPACE,
        current / "evidence.json": json.dumps(EVIDENCE_SCHEMA, indent=2) + "\n",
        current / "docs" / "README.md": "# Current architecture documentation\n\nOnly evidence-backed claims belong here.\n",
        current / "adrs" / "README.md": "# Architecture Decision Records\n",
    }
    created: list[str] = []
    for path, content in files.items():
        if not path.exists():
            path.write_text(content)
            created.append(str(path.relative_to(project)))
    config = {
        "schema_version": 1,
        "structurizr_image": IMAGE,
        "architecture_dir": "architecture",
        "managed_files": managed_manifest(project),
    }
    write_json(config_path(project), config)
    return {"initialized": True, "created": created, "project": str(project)}


def status(project_arg: str | Path) -> dict[str, Any]:
    project = project_root(project_arg)
    config = load_config(project)
    changed: list[str] = []
    for rel, digest in config.get("managed_files", {}).items():
        path = project / rel
        if not path.exists() or _sha256(path.read_bytes()) != digest:
            changed.append(rel)
    return {"project": str(project), "modified_managed_files": changed, "image": config["structurizr_image"]}


def validate_evidence(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or not isinstance(value.get("claims"), list) or not isinstance(value.get("gaps"), list):
        raise C4DocsError("Evidence must be a JSON object with `claims` and `gaps` lists.")
    for claim in value["claims"]:
        if not isinstance(claim, dict):
            raise C4DocsError("Each claim must be an object.")
        missing = {"statement", "sources", "confidence"} - claim.keys()
        if missing:
            raise C4DocsError(f"Evidence claim missing fields: {', '.join(sorted(missing))}")
        if claim["confidence"] not in {"high", "medium", "low"}:
            raise C4DocsError("Evidence confidence must be high, medium, or low.")
        if not isinstance(claim["sources"], list) or not claim["sources"]:
            raise C4DocsError("Evidence claims need at least one source path.")
    return value


def document_current(project_arg: str | Path, evidence_file: str | Path) -> dict[str, Any]:
    project = project_root(project_arg)
    load_config(project)
    evidence = validate_evidence(json.loads(Path(evidence_file).read_text()))
    destination = project / "architecture" / "current" / "evidence.json"
    write_json(destination, evidence)
    return {"updated": str(destination), "claims": len(evidence["claims"]), "gaps": len(evidence["gaps"])}


def baseline(project: Path) -> tuple[str, bytes, str]:
    commit = git(project, "rev-parse", "HEAD")
    try:
        content = _run(["git", "show", f"{commit}:architecture/current/workspace.dsl"], project).encode()
    except C4DocsError as exc:
        raise C4DocsError("Commit the current architecture baseline before creating a proposal.") from exc
    return commit, content, _sha256(content)


def proposal_dir(project: Path, proposal: str) -> Path:
    path = project / "architecture" / "proposals" / proposal
    if not path.exists():
        raise C4DocsError(f"Proposal not found: {proposal}")
    return path


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not slug:
        raise C4DocsError("Proposal title must contain letters or numbers.")
    return slug


def propose(project_arg: str | Path, proposal_id: str, title: str) -> dict[str, Any]:
    project = project_root(project_arg)
    load_config(project)
    commit, content, digest = baseline(project)
    name = f"{proposal_id}-{slugify(title)}"
    folder = project / "architecture" / "proposals" / name
    if folder.exists():
        raise C4DocsError(f"Proposal already exists: {name}")
    (folder / "adrs").mkdir(parents=True)
    (folder / "rendered").mkdir()
    (folder / "composed").mkdir()
    (folder / "delta.dsl").write_text(PROPOSAL_DELTA)
    (folder / "proposal.md").write_text(PROPOSAL_MARKDOWN.format(title=title, baseline_commit=commit, baseline_hash=digest))
    metadata = {
        "schema_version": 1,
        "id": proposal_id,
        "title": title,
        "status": "draft",
        "baseline_commit": commit,
        "baseline_workspace_sha256": digest,
    }
    write_json(folder / "proposal.json", metadata)
    return {"proposal": name, "path": str(folder), "baseline_commit": commit}


def compose(project_arg: str | Path, proposal: str) -> Path:
    project = project_root(project_arg)
    folder = proposal_dir(project, proposal)
    metadata = json.loads((folder / "proposal.json").read_text())
    commit = metadata["baseline_commit"]
    baseline_path = "architecture/current/workspace.dsl"
    raw = _run(["git", "show", f"{commit}:{baseline_path}"], project).encode()
    if _sha256(raw) != metadata["baseline_workspace_sha256"]:
        raise C4DocsError("Pinned baseline model hash does not match its Git revision.")
    rendered = folder / "composed"
    rendered.mkdir(exist_ok=True)
    (rendered / "baseline.dsl").write_bytes(raw)
    delta = (folder / "delta.dsl").read_text()
    if not re.search(r'workspace extends\s+"[^"]+"', delta):
        raise C4DocsError("delta.dsl must extend the pinned baseline workspace.")
    delta = re.sub(r'workspace extends\s+"[^"]+"', 'workspace extends "baseline.dsl"', delta, count=1)
    workspace = rendered / "workspace.dsl"
    workspace.write_text(delta)
    return workspace


def docker(project: Path, arguments: list[str]) -> None:
    image = load_config(project)["structurizr_image"]
    _run(["docker", "run", "--rm", "-v", f"{project}:/workspace", "-w", "/workspace", image, *arguments], project)


def validate(project_arg: str | Path, proposal: str | None = None) -> dict[str, Any]:
    project = project_root(project_arg)
    load_config(project)
    if proposal:
        workspace = compose(project, proposal)
        workdir = workspace.parent.relative_to(project).as_posix()
        docker(project, ["validate", "-workspace", f"{workdir}/workspace.dsl"])
        return {"valid": True, "workspace": str(workspace)}
    workspace = project / "architecture" / "current" / "workspace.dsl"
    docker(project, ["validate", "-workspace", str(workspace.relative_to(project))])
    return {"valid": True, "workspace": str(workspace)}


def render(project_arg: str | Path, proposal: str | None = None) -> dict[str, Any]:
    project = project_root(project_arg)
    load_config(project)
    if proposal:
        workspace = compose(project, proposal)
        output = proposal_dir(project, proposal) / "rendered"
    else:
        workspace = project / "architecture" / "current" / "workspace.dsl"
        output = project / "architecture" / "current" / "rendered"
    output.mkdir(exist_ok=True)
    work = workspace.relative_to(project).as_posix()
    out = output.relative_to(project).as_posix()
    docker(project, ["export", "-workspace", work, "-format", "svg", "-output", f"{out}/svg"])
    docker(project, ["export", "-workspace", work, "-format", "png", "-output", f"{out}/png"])
    return {"workspace": str(workspace), "output": str(output), "formats": ["svg", "png"]}


def serve(project_arg: str | Path, port: int = 8080) -> dict[str, Any]:
    project = project_root(project_arg)
    image = load_config(project)["structurizr_image"]
    data = project / "architecture" / "current"
    command = ["docker", "run", "--rm", "-p", f"{port}:8080", "-v", f"{data}:/usr/local/structurizr", image, "local"]
    subprocess.Popen(command, cwd=project)
    return {"url": f"http://localhost:{port}", "message": "Structurizr Local started"}


def reconcile(project_arg: str | Path, proposal: str, status_value: str, evidence_file: str | Path, workspace_file: str | Path | None) -> dict[str, Any]:
    if status_value not in {"complete", "partial", "rejected", "superseded"}:
        raise C4DocsError("Status must be complete, partial, rejected, or superseded.")
    project = project_root(project_arg)
    folder = proposal_dir(project, proposal)
    evidence = validate_evidence(json.loads(Path(evidence_file).read_text()))
    if status_value in {"complete", "partial"}:
        if workspace_file is None:
            raise C4DocsError("A reviewed, evidence-backed --workspace is required when promoting changes.")
        source = Path(workspace_file)
        if not source.exists():
            raise C4DocsError(f"Workspace file not found: {source}")
        shutil.copyfile(source, project / "architecture" / "current" / "workspace.dsl")
        write_json(project / "architecture" / "current" / "evidence.json", evidence)
    metadata = json.loads((folder / "proposal.json").read_text())
    metadata["status"] = status_value
    write_json(folder / "proposal.json", metadata)
    return {"proposal": proposal, "status": status_value, "baseline_updated": status_value in {"complete", "partial"}}
