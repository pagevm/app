# Ticket 010: Migrate marketplace catalog and Lockerless manifest to pagevm

- **ID**: ticket-010
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-21

## Goal and scope

Migrate marketplace publisher catalog (`docs/SERVICE/marketplaces.csv`), documentation (`docs/SERVICE/MARKETPLACES.md`), and Lockerless portal manifest (`docs/SERVICE/lockerless-portals.json`) from legacy `onitok-com/app` (`portal-onitok-*`) to `pagevm/app` (`portal-pagevm-*`, `scope://pagevm.com/pagevm/marketplaces`, `https://github.com/pagevm`). Preserve existing `portal-onitok-*` Lockerless vault entries during additive import of the 15 public `portal-pagevm-*` URL entries.

## Acceptance criteria

- [x] AC-01: Update `docs/SERVICE/marketplaces.csv`, `docs/SERVICE/MARKETPLACES.md`, and `docs/SERVICE/lockerless-portals.json` to `pagevm/app` (`portal-pagevm-*`, clean n8n verification link, `2026-12-21` MCP OAuth check).
- [x] AC-02: Import the 15 public `portal-pagevm-*` URL entries into Lockerless with dry-run verification while preserving existing `portal-onitok-*` entries.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | M |
| Estimated effort | 52 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
