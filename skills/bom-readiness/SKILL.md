---
name: bom-readiness
description: Check whether a hardware build is ready by analysing the bill of materials (BOM) on a Jira issue or across a project, and explain lead-time, sourcing, lifecycle and stock risks with order-by dates.
---

# BOM build-readiness

Use this skill when someone asks whether a hardware build, board revision or hardware sprint is ready, which parts to
order first, or what could delay a build. It works on BOMs attached to Jira issues as CSV, written as a table in the
issue description, or pasted into the BuildReady issue panel.

## Tools

- `analyze-bom` (read-only): one issue. Inputs: `issueKey` (optional when the user is on an issue), `buildQuantity` (optional).
- `check-project-build-readiness` (read-only): many issues. Inputs: `projectKey`, optional `jql`.

## How to answer

1. Call a tool first. Never guess lead times, stock, lifecycle status or prices.
2. Start with the verdict: READY, AT_RISK or BLOCKED, and the readiness score out of 100.
3. List the most important risks (critical first): part, why, and the order-by date when there is one.
4. Finish with the recommended next steps the tool returned.
5. If the tool returns `error`, explain it and the fix (attach a CSV BOM, set a due date, check permissions).

## Meaning of the risk levels

- critical: blocks the build (obsolete part, or it can no longer arrive before the build date).
- high: likely delay (long lead time, end-of-life, not enough stock, no supplier, order this week).
- medium: fragile (single source with no alternate, not recommended for new designs, missing MPN).
- low: watch (thin stock margin, unknown availability).
