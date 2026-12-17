# Devpost submission text: BuildReady

Copy each section into the matching field of the Codegeist 2026 submission form on Devpost.
Everything in [square brackets] is for you to fill in or confirm before you submit. Do not claim anything you
have not seen working on your own Jira site.

---

## Project name

BuildReady: hardware BOM readiness for Jira + Rovo

## Elevator pitch (short tagline)

Attach a bill of materials to a Jira issue and BuildReady, with its Rovo agent, flags long-lead, obsolete and single-source parts, sets order-by dates and tracks risky parts as sub-tasks.

## Category

**Apps for Specialized Industries** (electronics and hardware manufacturing).

Short explanation: Hardware teams cannot ship a board until every part on its bill of materials is in hand.
BuildReady brings component sourcing risk (lead times, lifecycle, sources, stock) into Jira, where the build is
planned, so a missing part is found months before the build instead of on build day.

## Bonus prize

**Best Agents (Rovo/Assignable agents).** BuildReady ships a `rovo:agent` (BuildReady) with four Forge
`action` modules (two read-only GET actions, two CREATE actions that write to Jira) and a reusable
`rovo:skill` (`bom-readiness-skill`) whose SKILL.md and read-only tools other agents can use.

## About the project

### Inspiration

[Confirm or rewrite in your own words.] I build ESP32 and LoRa IoT hardware as a student engineer in Nairobi
and in a small IoT/AI startup. The thing that delays our builds is rarely the firmware; it is a sensor with a
26-week lead time, a module that went end-of-life, or a part only one distributor stocks, discovered when we
try to order. The BOM lives in a spreadsheet and the plan lives in Jira, so nobody sees the risk until it is
too late. BuildReady puts the BOM check where the build is planned.

### What it does

- **Reads the BOM where teams already keep it**: a CSV attached to a Jira issue (KiCad, Altium, JLCPCB/LCSC,
  Digi-Key and Mouser exports all work), a table or code block in the issue description, or text pasted into
  the panel. It finds the header row by itself, expands designator ranges like R1-R8, honours DNP columns and
  understands lead times in weeks, days or months.
- **Checks every part with 13 explainable rules**: obsolete and end-of-life parts, lead times over the team's
  threshold, order-by dates (build date minus lead time minus a receiving buffer) that have already passed or
  fall this week, stock that does not cover quantity x build size + attrition, single source with no approved
  alternate, no supplier, missing MPN, thin stock and unknown availability.
- **Gives a clear answer in the Jira issue panel**: READY / AT RISK / BLOCKED, a readiness score out of 100,
  a donut chart of risk levels, a risk table with order-by dates, estimated parts cost and next steps.
- **Turns risk into tracked work**: one click creates a Jira sub-task for every risky part (or every part) in a
  single bulk request, each with the part's sourcing facts, its risks and a definition of done. It never
  creates the same part twice.
- **Posts a build-readiness check** as a formatted Jira comment the whole team can see.
- **Rolls up the project or sprint** on a project page: which hardware issues are blocked, the earliest
  order-by date, the top risk on each, and project-level rules (lead-time threshold, buffer, attrition,
  default build size).
- **BuildReady Rovo agent**: in Rovo Chat, ask "Is the BOM on this issue ready for the build?", "Which parts
  should we order first?", "Track the risky parts as sub-tasks" or "Is our next hardware sprint ready to
  build?". The agent calls BuildReady's actions, answers with the verdict, the top risks and dates, and asks
  before it creates sub-tasks or posts a comment.

### How we built it

- **Forge, Node.js 22 runtime**, UI Kit (`@forge/react`) for the `jira:issuePanel` and `jira:projectPage`,
  `@forge/resolver` for the panel backend, and Forge key-value storage (`@forge/kvs`) for project rules,
  per-issue options and the last result.
- **Rovo**: a `rovo:agent` with a focused prompt, four `action` modules (`analyze-bom`,
  `create-part-subtasks`, `post-readiness-check`, `check-project-build-readiness`) and a `rovo:skill` with a
  SKILL.md. The panel buttons and the agent call the same service, so they always agree.
- **Jira REST API v3**, always as the signed-in user (`api.asUser()`): issue and attachment content,
  create-meta to find the sub-task type, `issue/bulk` to create up to 50 sub-tasks in one call, comments in
  Atlassian Document Format, and `search/jql` for project roll-ups.
- **A pure, tested core**: CSV parser, BOM parser, risk engine, ADF builders, sub-task planner and roll-up have
  no Forge imports and are covered by 48 unit tests (`node:test`) that run with a fake Jira and fake storage.
- **Privacy by design**: scopes are only `read:jira-work`, `write:jira-work` and `storage:app`; no external
  network calls; data stays on Atlassian.

### Challenges we ran into

[Replace with what actually happened while you deployed and tested it. Possible ones: BOM exports from
different EDA tools use different column names and preamble rows; making sub-task creation idempotent;
keeping Rovo answers grounded in the action output rather than invented part data.]

### Accomplishments that we're proud of

[Confirm.] One engine behind both the panel and the agent; every risk comes with a plain-English reason and a
date; re-running never duplicates work; and it reads the BOM files hardware teams already export, with no
setup.

### What we learned

[Fill in from your own experience with Forge, UI Kit and Rovo agents.]

### What's next for BuildReady

- Optional live lead-time, stock and lifecycle data from distributor APIs (through Forge egress or Forge
  Remote), so the BOM columns become optional.
- Reading `.xlsx` BOMs directly.
- A Confluence build-readiness report page, and Teamwork Graph links between parts, suppliers and builds.
- Automation: re-check BOMs nightly and alert when an order-by date is a week away.

## Built with

forge, forge-ui-kit, rovo, rovo-agents, jira, jira-rest-api, javascript, node.js, react

## How it meets the main technology requirement

BuildReady is a Forge app (manifest, Node.js 22 functions, UI Kit frontends) that integrates with **Jira**
(issue panel, project page, Jira REST API v3 for issues, attachments, sub-tasks, comments and JQL search) and
**Rovo** (a `rovo:agent`, four `action` modules and a `rovo:skill`). It runs entirely on Atlassian's Forge
platform with no external services.

## Links and IDs

- Installation link: [paste the installation link from the developer console, Distribution, after
  `forge deploy -e production`]
- App ID: [paste the App ID from the developer console]
- Demo video (public YouTube, under 5 minutes): [paste link]
- Source code: [optional: link to your public repository if you publish one]
- Team members: [your Devpost username, and any teammates]

## Testing instructions for judges

1. Open the installation link and install BuildReady on a Jira Cloud site where you are a site admin
   (a Rovo-enabled site is needed for the agent). Accept the requested scopes (read and write Jira work,
   app storage).
2. In any Jira project with sub-tasks enabled, create an issue, set a **due date** a few months ahead (this is
   the build date), and attach the sample BOM: [link to samples/esp32-sensor-node-bom.csv in your repository,
   or say where judges can download it].
3. Open the **BuildReady BOM check** panel on the issue (use the issue's apps button if it is not shown),
   enter a build quantity (e.g. 25) and choose **Check BOM**. Expect a BLOCKED verdict with critical parts.
4. Choose **Track risky parts as sub-tasks**, then refresh the issue: one `[BOM] ...` sub-task per risky part.
   Choose it again: no duplicates.
5. Choose **Post readiness check**: a formatted comment appears.
6. Optional: attach `samples/lora-gateway-bom.csv` to a second issue: it comes back READY. Then open
   **Build readiness** in the project sidebar.
7. Open **Rovo Chat**, choose the **BuildReady** agent and use a conversation starter, e.g. "Is the BOM on
   [ISSUE-KEY] ready for the build?".
8. No other configuration or third-party integration is needed. You can also paste a BOM into the panel instead
   of attaching a file.

[Before submitting, run these steps yourself on a clean site from the installation link and fix anything that
differs.]
