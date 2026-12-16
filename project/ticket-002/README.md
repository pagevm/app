# Ticket 002: Build Onitok Studio web and desktop profiles with an opt-in TellMesh model bridge

- **ID**: ticket-002
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION to build and publish Onitok Studio browser and desktop applications with a TellMesh-compatible local model endpoint. Keep owner approval and OQLLM authorization external. No live grant or existing model publication.

## Acceptance criteria

- [x] AC-01: Create, save and run browser GGUF profiles in WebAssembly and desktop profiles using local models.
- [x] AC-02: Opt-in exact model adapter for TellMesh and existing OQLLM routing. Test in isolation with real model inference.
- [x] AC-03: Build web and desktop artifacts. Verify HTTPS delivery and document limits.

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
