# Ticket 005: Build scoped Onitok account panel with PersonAuth and TellMesh consent links

- **ID**: ticket-005
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION to build the user.onitok.com account panel with PersonAuth, exact scoped model records, workspace selection and TellMesh access management through the owner console. User approved the portal and private account metadata storage only. Leave registration to the PersonAuth operator. Keep sign-in disabled until confirmed. Provide a guest preview without persistence.

## Acceptance criteria

- [x] AC-01: Support PKCE sign-in, verified identity, logout and no guest authority.
- [x] AC-02: Isolate metadata by issuer, account and scope. Provide explicit links to Studio, Lab and TellMesh.
- [x] AC-03: Verify login integration, access denial, account isolation and UI locally. Preserve previous docroot if deployment is approved.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
