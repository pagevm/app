# Ticket 009: Adapt required-checks repository to pagevm/app

- **ID**: ticket-009
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-21

## Goal and scope

Adapt `.governance/required-checks.json` repository binding from `onitok-com/app` to `pagevm/app` after GitHub repository transfer so `check_required_checks.py` and `./project/governance-check.sh` pass cleanly (`GOV-SYNC-001`). No workflow job names or branch rules are changed.

## Acceptance criteria

- [x] AC-01: Update `.governance/required-checks.json` `repository` field to `pagevm/app` and verify `check_required_checks.py`, `governance-check.sh`, and `wellman check`.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
