# Ticket 006: Verify PersonAuth readiness and recover expired Onitok login attempts

- **ID**: ticket-006
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION to continue verification of PersonAuth login to user.onitok.com. Reproduce the delayed callback observed with a local mailbox and provide a safe retry. Leave client registration to the operator. No live changes without separate approval. No real mail, account login or automatic grants.

## Acceptance criteria

- [x] AC-01: Distinguish an expired matching login from denial and a foreign callback. Never redeem an expired code or discard another tab’s live attempt.
- [x] AC-02: Allow deliberate retry with a fresh S256 transaction after a timeout. Maintain disabled mode, one-use state and CSRF.
- [x] AC-03: Provide a read-only check separating provider readiness from portal activation. Verify with synthetic tests, Chrome and public metadata.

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
