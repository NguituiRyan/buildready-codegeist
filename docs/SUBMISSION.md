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

We build ESP32 and LoRa IoT hardware in Nairobi. What delays our builds is rarely the firmware. It is a sensor with a 26-week lead time, a module that went end-of-life, or a part only one distributor stocks, found when we try to order. The BOM lives in a spreadsheet and the plan lives in Jira, so nobody sees the risk until it is too late. BuildReady puts the BOM check where the build is planned.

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
  no Forge imports and are covered by unit tests (`node:test`) that run with a fake Jira and fake storage.
- **Privacy by design**: scopes are only `read:jira-work`, `write:jira-work` and `storage:app`; no external
  network calls; data stays on Atlassian.

### Challenges we ran into

- **A false "ready".** Our first engine gave a BOM with no supplier, lead-time, stock or lifecycle columns a READY verdict at 80/100, because it found nothing wrong. Absence of data is not readiness, so that case now gets its own NO DATA verdict that names the columns to add.
- **Floating-point quantities.** 100 parts at 10% attrition came out as 110.00000000000001 and rounded up to 111. Quantities are now rounded to six decimal places before rounding up.
- **The agent filling its own search.** Asked whether a sprint was ready, the Rovo agent's JQL could fill its 10-issue limit with BuildReady's own `[BOM]` sub-tasks. Project searches now always exclude sub-tasks and done issues, whatever JQL the user adds.
- **Silent failures.** A failed call left a panel button spinning, and Forge platform errors (permissions, rate limits) surfaced as "Something went wrong". Every call now resets its state on failure and shows the real cause.
- **Never duplicating work.** Re-running "Track risky parts" had to be safe even on sites without labels on sub-tasks, so each sub-task is matched to its part by the full part label in its summary.
- **Narrow layouts.** At phone width the verdict label was cut to "Blo…" and the risk table's rows grew very tall. The summary row now wraps and the tables scroll sideways at a readable width.


### Accomplishments that we're proud of

One engine behind both the panel and the agent; every risk comes with a plain-English reason and a
date; re-running never duplicates work; and it reads the BOM files hardware teams already export, with no
setup.

### What we learned

- Keep the decision logic pure and share it. The panel buttons and the Rovo actions call the same service, so the agent can never contradict the panel, and the engine is unit-tested without Forge (68 tests).
- An agent that writes to Jira should say exactly what it will create and wait for a yes; read-only actions can answer straight away.
- Explainability matters more than the score. Every risk names its rule, its numbers and an order-by date, which is what a hardware lead needs to act.
- Forge's distribution path: a developer space, an installation link shared with anyone, and with no egress the app is eligible for the Runs on Atlassian program.
- Test UI Kit panels at phone width; layouts that look fine on desktop break in a narrow issue panel.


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

- Installation link: in the Devpost submission (the app is shared with anyone through its installation link)
- App ID: `21ce2549-2cd0-438c-9272-24969bf088c6`
- Demo video (public YouTube, 2 min 21 s): in the Devpost submission
- Source code: https://github.com/NguituiRyan/buildready-codegeist
- Team: Gitahi Githinji and Ryan Nguitui Kamau


## Testing instructions for judges

No setup or data is needed; the app ships two sample BOMs.

1. Open the installation link, choose your Jira Cloud site and install BuildReady. (Rovo must be enabled on the site for steps 7 and 8.)
2. In any Jira project with sub-tasks, create an issue and set its **Due date**; BuildReady treats it as the build date. No attachment is needed.
3. Open the issue, choose the **Apps** button under the title and pick **BuildReady BOM check**.
4. Under **Try with a sample BOM**, choose **ESP32 sensor node**. The result is labelled **Sample data**: a BLOCKED verdict, a readiness score, a risk chart, and **Risks / All parts / Next steps** tabs. **LoRa gateway** comes back READY.
5. Choose **Track risky parts as sub-tasks**: nine `[BOM]` sub-tasks appear (the issue refreshes on its own). To check duplicate prevention, choose **ESP32 sensor node** again, then **Track risky parts as sub-tasks** again: "Nothing new to create. 9 part(s) already tracked."
6. Attachments and comments: download https://raw.githubusercontent.com/NguituiRyan/buildready-codegeist/main/samples/esp32-sensor-node-bom.csv, attach it to an issue with a due date, choose **Check BOM**, then **Post readiness check**; a formatted comment appears.
7. Open the project's **Build readiness** page (a project tab; under **More** if hidden). Choose **Re-scan** to list issues with attached BOMs, worst first, with the earliest order-by date. Project admins can change the rules and **Save rules**.
8. Open **Rovo Chat**, choose the **BuildReady** agent and ask "Is the BOM on <issue key> ready for the build?". Then ask "Track the risky parts on <issue key> as sub-tasks": it says what it will create and waits for your go-ahead.

Checked on our own site with production version 2.3.0 on 21 December 2026.
