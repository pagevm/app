# Ticket 004: Apply WellManifest scopes to Onitok models, actions and PersonAuth sharing

- **ID**: ticket-004
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION to apply wellmanifest/scope to Onitok actions, profiles and model sharing with PersonAuth and TellMesh. Do not issue production credentials or modify grants.

## Acceptance criteria

- [x] AC-01: Scope local profiles, apply exact service and session matching across Studio and Desktop.
- [x] AC-02: Verify PersonAuth subject and active TellMesh authorization before sharing. Reject mismatches and expired or revoked authority.
- [x] AC-03: Exercise real runtime and negative tests, document deployment and compatibility.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 64/100 |
| Complexity | L |
| Estimated effort | 66 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
