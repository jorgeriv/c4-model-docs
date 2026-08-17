from __future__ import annotations

CURRENT_WORKSPACE = '''workspace "Architecture baseline" "Verified current-state architecture" {
    !identifiers hierarchical

    model {
        system = softwareSystem "System" "Replace with the verified system name." {
            application = container "Application" "Replace with an evidence-backed responsibility." "Technology"
        }
    }

    views {
        systemContext system "system-context" "Verified system context" {
            include *
            autoLayout lr
        }
        container system "system-containers" "Verified containers" {
            include *
            autoLayout lr
        }
        styles {
            element "Software System" { background "1168bd" color "ffffff" }
            element "Container" { background "438dd5" color "ffffff" }
        }
    }
}
'''

PROPOSAL_DELTA = '''workspace extends "../../current/workspace.dsl" {
    model {
        // Add only proposed, temporary, deprecated, or changed elements here.
        // Reuse baseline identifiers with !element when extending an existing element.
    }

    views {
        systemLandscape "proposal-base" "Combined baseline and proposal" {
            include *
            autoLayout lr
        }
        filtered proposal-base exclude "Proposed,Temporary,Deprecated" "current" "Current state" { }
        filtered proposal-base include "Element,Relationship,Proposed,Temporary" "target" "Target state" { }
        systemLandscape "transition" "Transition state" {
            include *
            autoLayout lr
        }
        styles {
            element "Proposed" { background "6f42c1" color "ffffff" stroke "6f42c1" }
            element "Temporary" { background "d97706" color "ffffff" stroke "d97706" }
            element "Deprecated" { background "6b7280" color "ffffff" opacity "45" }
            relationship "Proposed" { color "6f42c1" style dashed }
            relationship "Temporary" { color "d97706" style dashed }
        }
    }
}
'''

PROPOSAL_MARKDOWN = '''# {title}

Status: Draft

## Intent

Describe the intended architecture change and why it is needed.

## Baseline

- Git commit: `{baseline_commit}`
- Workspace SHA-256: `{baseline_hash}`

## Evidence and assumptions

List repository evidence separately from design assumptions. Unknowns must remain open questions.

## Migration

Describe transition-state compatibility, rollout, rollback, and removal criteria for temporary elements.

## Views

- Current: `rendered/svg/current.svg`
- Transition: `rendered/svg/transition.svg`
- Target: `rendered/svg/target.svg`
'''

EVIDENCE_SCHEMA = {
    "claims": [],
    "gaps": [],
}

PLAN_ARCHITECTURE_IMPACT = '''
## Architecture impact

Impact: None | Update existing | New proposal

Affected model identifiers:

Current-state evidence:

Proposed change:

Migration and compatibility concerns:

C4 artifacts:
'''.lstrip()
