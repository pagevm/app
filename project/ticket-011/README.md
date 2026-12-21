# Ticket 011: Migrate publisher checklist and CoTutorial to pagevm

- **ID**: ticket-011
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-21

## Goal and scope

Migrate `app/publisher/{portals.json,access.py,publisher.cotutorial.json,README.md}` and `tests/publisher_access.py` from `onitok-com` (`scope://onitok.com/onitok-com/marketplaces`, `portal-onitok-*`, obsolete `https://user.onitok.com/callback.php`) to `pagevm` (`scope://pagevm.com/pagevm/marketplaces`, `portal-pagevm-*`, `https://github.com/pagevm`, `pagevm-app`).

## Acceptance criteria

- [x] AC-01: Migrate `app/publisher/portals.json`, `access.py`, `publisher.cotutorial.json`, `README.md`, and `tests/publisher_access.py` to `pagevm`.
- [x] AC-02: Verify all publisher unit tests (`unittest discover -s tests -p 'publisher*.py'`), cross-worktree parity with `ticket-010`'s `docs/SERVICE/marketplaces.csv`, and live `access.py report` HTML output.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 60/100 |
| Complexity | M |
| Estimated effort | 59 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
