# C4 Model Docs

`c4docs` keeps evidence-backed C4 architecture documentation in a Git repository. Structurizr DSL is the source of truth; proposed architecture remains separate from verified current state.

## Install

```sh
python3 -m pip install -e .
python3 scripts/bootstrap.py --project /path/to/git-project
```

The bootstrap command installs the `c4-architecture` Codex skill into `~/.codex/skills` by default and initializes the selected Git project. Pass `--skill-dir` to use a different Codex skills directory.

## Commands

```sh
c4docs init --project .
c4docs document-current --project . --evidence evidence.json
c4docs propose --project . --id 001 --title "Introduce events"
c4docs validate --project . --proposal 001-introduce-events
c4docs render --project . --proposal 001-introduce-events
c4docs serve --project .
```

Docker is required for `validate`, `render`, and `serve`. The pinned Structurizr image is configured in `.c4docs/config.json`.
