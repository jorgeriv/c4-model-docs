---
description: Create or update an explicit C4 proposal from the active Spec Kit plan.
---

Read the active feature's `plan.md`. Locate its `Architecture impact` section.

- Run `python -m c4docs.speckit --plan <active plan.md> --id <feature number> --project <repository>`.
- If the impact is `None`, report that no C4 proposal is needed and make no changes.
- Otherwise, populate the proposal with evidence, assumptions, current/transition/target views, and a link back to `plan.md`.
- Never modify `architecture/current/` from this command.
