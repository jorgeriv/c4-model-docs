from __future__ import annotations

import json
import subprocess
from pathlib import Path

import tempfile
import unittest
from unittest.mock import patch

from c4docs import core
from c4docs.speckit import propose_from_plan


def git_init(path: Path) -> None:
    subprocess.run(["git", "init"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=path, check=True)


def commit(path: Path, message: str = "baseline") -> None:
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=path, check=True, capture_output=True)


def evidence() -> dict:
    return {"claims": [{"statement": "Application exposes HTTP.", "sources": ["src/app.py", "Dockerfile"], "confidence": "high"}], "gaps": [{"question": "Production topology", "searched": ["deploy/"]}]}


class CoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        git_init(self.project)
        core.init(self.project)
        commit(self.project)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_init_is_idempotent_and_tracks_modified_files(self) -> None:
        self.assertFalse(core.init(self.project)["initialized"])
        workspace = self.project / "architecture/current/workspace.dsl"
        workspace.write_text(workspace.read_text() + "\n// maintained\n")
        self.assertIn("architecture/current/workspace.dsl", core.status(self.project)["modified_managed_files"])

    def test_document_propose_and_compose(self) -> None:
        source = self.project / "evidence-input.json"
        source.write_text(json.dumps(evidence()))
        result = core.document_current(self.project, source)
        self.assertEqual(result["claims"], 1)
        proposal = core.propose(self.project, "001", "Introduce events")
        composed = core.compose(self.project, proposal["proposal"])
        self.assertTrue(composed.exists())
        self.assertIn('workspace extends "baseline.dsl"', composed.read_text())
        metadata = json.loads((Path(proposal["path"]) / "proposal.json").read_text())
        self.assertTrue(metadata["baseline_workspace_sha256"])

    def test_reconcile_requires_reviewed_workspace(self) -> None:
        proposal = core.propose(self.project, "001", "Refactor API")["proposal"]
        evidence_file = self.project / "evidence-input.json"
        evidence_file.write_text(json.dumps(evidence()))
        with self.assertRaises(core.C4DocsError):
            core.reconcile(self.project, proposal, "complete", evidence_file, None)
        reviewed = self.project / "reviewed.dsl"
        reviewed.write_text((self.project / "architecture/current/workspace.dsl").read_text() + "\n// reviewed\n")
        result = core.reconcile(self.project, proposal, "complete", evidence_file, reviewed)
        self.assertTrue(result["baseline_updated"])

    def test_render_uses_pinned_workspace(self) -> None:
        proposal = core.propose(self.project, "001", "Events")["proposal"]
        calls: list[list[str]] = []
        with patch.object(core, "docker", lambda _project, args: calls.append(args)):
            output = core.render(self.project, proposal)
        self.assertEqual(output["formats"], ["svg", "png"])
        self.assertEqual(calls[0][0], "export")
        self.assertEqual(calls[1][0], "export")

    def test_bootstrap_is_idempotent_and_preserves_skill_edits(self) -> None:
        root = Path(__file__).resolve().parents[1]
        skills = self.project / "skills"
        command = ["python3", str(root / "scripts/bootstrap.py"), "--project", str(self.project), "--skill-dir", str(skills)]
        first = subprocess.run(command, cwd=root, check=True, capture_output=True, text=True)
        self.assertIn('"copied"', first.stdout)
        skill_file = skills / "c4-architecture" / "SKILL.md"
        skill_file.write_text(skill_file.read_text() + "\n<!-- local customization -->\n")
        second = subprocess.run(command, cwd=root, check=True, capture_output=True, text=True)
        self.assertIn('"preserved"', second.stdout)
        self.assertIn("local customization", skill_file.read_text())

    def test_speckit_adapter_skips_none_and_links_proposals(self) -> None:
        plan = self.project / "plan.md"
        plan.write_text("# Add a button\n\n## Architecture impact\n\nImpact: None\n")
        skipped = propose_from_plan(str(self.project), str(plan), "001")
        self.assertFalse(skipped["created"])
        plan.write_text("# Introduce events\n\n## Architecture impact\n\nImpact: New proposal\n")
        created = propose_from_plan(str(self.project), str(plan), "002")
        self.assertTrue(created["created"])
        self.assertIn("C4 proposal:", plan.read_text())
