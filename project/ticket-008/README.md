# Ticket 008: Run guided publisher access checks and Firefox handoff with Cotutorial

- **ID**: ticket-008
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under PLF-003. Verify publisher prerequisites with existing Lockerless access. Create a local Cotutorial with explicit browser handoff for missing access and open Firefox and webmail. Use only origin-bound API operations and secret-free reports. No password extraction, inbox reads, OTP forwarding, approval changes or external submissions.

## Acceptance criteria

- [x] AC-01: Check exact publisher origins and distinguish URL bookmarks from account evidence, API access and unconfirmed roles.
- [x] AC-02: Run a local Cotutorial, surface missing providers and open fixed trusted pages for user-managed Firefox sign-in and webmail.
- [x] AC-03: Verify redaction, failures, duplicate and expired entries, disallowed URLs, browser handoff and CLI behavior.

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
