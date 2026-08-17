---
name: c4-architecture
description: Create and maintain evidence-backed C4 software architecture documentation with Structurizr DSL. Use when documenting an existing repository, creating Context/Container/Component/Deployment/Dynamic views, proposing an architecture change or refactor, reconciling implemented architecture, or linking a Spec Kit plan to C4 diagrams.
---

# C4 architecture

Use `c4docs` in the target Git repository. Treat `architecture/current/` as verified present-state documentation; never put speculative elements there.

## Workflow

1. Run `c4docs init --project .` if `.c4docs/config.json` is absent.
2. Inspect repository code, configuration, infrastructure, tests, and deployed-service definitions. Create evidence JSON using `references/evidence.md`; record uncertainty as a gap.
3. Update evidence with `c4docs document-current --evidence <file>`. Edit `architecture/current/workspace.dsl` only for claims supported by that evidence.
4. Run `c4docs validate`, then `c4docs render` after Docker is available.

## Change proposals

Use `c4docs propose --id <number> --title <title>` for features or refactors that change architecture. It pins the committed baseline and creates a delta workspace.

- Add proposed elements and relationships only to `delta.dsl`.
- Tag future elements/relationships `Proposed`; tag migration-only parts `Temporary`; tag removals `Deprecated`.
- Keep the generated current, transition, and target views meaningful and link them from `proposal.md`.
- Do not copy proposed elements into `architecture/current/` before they are implemented and re-evidenced.

## Reconciliation

After implementation, inspect the repository again. Produce a reviewed current workspace and evidence file, then run `c4docs reconcile --proposal <id> --status complete --evidence <file> --workspace <workspace.dsl>`. Use `partial`, `rejected`, or `superseded` when promotion is not appropriate.

## Spec Kit

When a Spec Kit plan has architectural impact, use the optional `speckit.c4.propose` command. It is explicit; do not create diagrams automatically after every plan. Read `references/evidence.md` before performing a brownfield or reconciliation workflow.
