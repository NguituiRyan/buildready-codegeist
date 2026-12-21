# BuildReady: hardware BOM readiness for Jira, with a Rovo agent

BuildReady is an Atlassian Forge app for hardware and electronics teams that plan their builds in Jira.
Attach a bill of materials (BOM) to a Jira issue and BuildReady tells you, before the build, whether the
sourcing risks using the data supplied. It works best with supplier, lead time and stock columns; when sourcing data is absent, it tells you what is missing:

- **Reads real-world BOMs**: CSV/TSV exports from KiCad, Altium, EasyEDA/JLCPCB (LCSC Part #), Digi-Key
  and Mouser carts, or a hand-made sheet. It also reads a BOM table or code block in the issue description,
  or a BOM pasted into the panel.
- **Checks every part** against 13 explainable rules: long lead times, order-by dates that have already
  passed for the build date, single source with no alternate, no supplier, missing MPN, obsolete /
  end-of-life / NRND parts, stock that does not cover the build (quantity per unit x build quantity +
  attrition), thin stock and unknown availability.
- **Gives a verdict**: READY, AT RISK or BLOCKED, a readiness score out of 100, a donut chart of risk
  levels, a risk table with order-by dates and concrete next steps.
- **Turns the BOM into tracked work**: one Jira sub-task per risky part (or every part), created in one
  bulk call, with the part's sourcing facts, risks and a definition of done. Re-running never duplicates
  a part.
- **Posts a build-readiness check** as a formatted Jira comment.
- **Rolls up a project or sprint** on a project page and through the agent: which hardware issues are
  blocked, the earliest order-by date and the top risk on each.
- **BuildReady Rovo agent** answers "Is this BOM ready?", "Which parts should we order first?",
  "Track the risky parts as sub-tasks" and "Is our next hardware sprint ready to build?" using the same
  engine. Its read-only tools are also published as a reusable `rovo:skill`.

Category: **Apps for Specialized Industries** (electronics / hardware manufacturing).
Bonus: **Best Agents** (`rovo:agent`, `action`, `rovo:skill` modules).

![Architecture](docs/architecture.svg)

## Forge modules and permissions

| Module | Key | What it does |
|---|---|---|
| `jira:issuePanel` (UI Kit, `render: native`) | `buildready-issue-panel` | BOM check, results, sub-task and comment buttons, paste box |
| `jira:projectPage` (UI Kit) | `buildready-project-page` | Project build-readiness table, re-scan with JQL, project rules |
| `rovo:agent` | `buildready-agent` | The BuildReady agent in Rovo Chat |
| `action` (Rovo actions) | `analyze-bom` (GET), `create-part-subtasks` (CREATE), `post-readiness-check` (CREATE), `check-project-build-readiness` (GET) | Tools the agent calls |
| `rovo:skill` (Preview) | `bom-readiness-skill` | Reusable skill (`skills/bom-readiness/SKILL.md`) over the two read-only actions |
| `function` | `resolver` + 4 action functions | Node.js 22 runtime |

Scopes: `read:jira-work`, `write:jira-work`, `storage:app`. Every Jira call runs **as the user**
(`api.asUser()`), so BuildReady can never see or change more than the person using it. The app makes no
calls outside Atlassian (no egress permissions). Data it keeps (settings, the last result per issue, a pasted
BOM) stays in Forge key-value storage.

## Install, deploy and try it on your own Jira site

You need Node.js 22 (the Forge CLI 16 supports `^22.23.4`, `^24.22.1` or `>=26.12.1`) and npm.

1. **Create a free Atlassian account** for development at <https://developer.atlassian.com> if you do not
   have one, and create an API token at <https://id.atlassian.com/manage/api-tokens>.
2. **Install the Forge CLI**: `npm install -g @forge/cli` then check with `forge --version`.
3. **Log in**: `forge login` (enter your email and the API token).
4. **Get the free Rovo-enabled development site**: `forge site provision`. Codegeist asks entrants to use this
   site rather than a normal cloud trial, because Rovo may be missing on a trial. Provisioning can take a
   while; you may press Ctrl+C and run the command again later to check its status. When it is ready, check
   that Jira can create issues and that Rovo Chat opens.
5. **Install dependencies** in this folder: `npm install`
6. **Register the app** under your account: `forge register buildready` (this writes your own app ID
   into `manifest.yml`).
7. **Check it**: `forge lint` (and `npm test` for the unit tests).
8. **Deploy**: `forge deploy` (development environment).
9. **Install on your site**: `forge install --product jira --site <your-site>.atlassian.net`
   (or `forge install --product jira --demo-site` for the site from step 4). Accept the scopes.
10. Use `forge logs` to see server-side logs, and `forge tunnel` to run your local code while testing.

### Share it with the judges (installation link)

1. `forge deploy -e production`
2. Open the app in the developer console (`forge console` prints the link), go to **Distribution**, choose
   **Edit**, pick **Sharing**, fill in the app details, choose **Jira**, and save.
3. Copy the **installation link** and the **App ID** from the console into the Devpost form.
   The person installing must be a site admin. An app with licensing in the manifest cannot be shared by link
   (BuildReady has none).

## How to test it

### Offline (no Atlassian account needed)

```bash
npm install
npm test                       # 68 unit tests: parser, risk rules, ADF, sub-task planner, service with fake Jira/KVS
npm run demo                   # analyses samples/esp32-sensor-node-bom.csv for 25 units
node scripts/demo.js samples/lora-gateway-bom.csv 10 2027-04-30
```

### In Jira (after deploy and install)

1. Create a Jira project (for example a Scrum project with key `HW`). Sub-tasks must be enabled (they are by
   default).
2. Create an issue, for example "Flood sensor node rev B: pilot build of 25 units". Set its **due date** a few
   months ahead (this is the build date) and attach `samples/esp32-sensor-node-bom.csv`.
3. Open the issue, then open the **BuildReady BOM check** panel (from the issue's apps button if it is not
   already shown). Set the build quantity to 25 and choose **Check BOM**. You should see a BLOCKED verdict,
   the score, the risk chart and the risk table (obsolete SHT21, 26-week BME280 with no stock, single-source
   parts, a part with no supplier).
4. Choose **Track risky parts as sub-tasks**. Refresh: one `[BOM] ...` sub-task per risky part appears.
   Choose it again: nothing is duplicated. **Track every part** adds the rest.
5. Choose **Post readiness check**: a formatted comment appears on the issue.
6. Create a second issue with `samples/lora-gateway-bom.csv` attached: it comes back READY.
7. Open **Build readiness** in the project sidebar: both issues are listed, worst first. Change a rule (for
   example the long lead-time threshold), choose **Save rules** (project admins only), then **Re-scan** to
   re-check the issues with it. After a re-scan the page lists only the issues that scan checked.
8. Open **Rovo Chat**, pick the **BuildReady** agent and try the conversation starters, for example
   "Is the BOM on HW-1 ready for the build?" or "Is project HW ready to build?". Ask it to track the risky
   parts: it should describe what it will create and wait for your go-ahead.

## BOM format

BuildReady finds the header row automatically (it may follow a few preamble lines) and matches these columns,
case and punctuation ignored:

| Field | Accepted headers (examples) |
|---|---|
| Designators | Designator, Reference, RefDes (ranges like `R1-R8` are expanded; quantity is counted if missing) |
| Manufacturer part number | MPN, Manufacturer Part Number, Mfr Part #, Part Number |
| Manufacturer | Manufacturer, Mfr |
| Description | Value, Comment, Description |
| Footprint | Footprint, Package |
| Quantity per unit | Qty, Quantity, Qty per board |
| Suppliers | Supplier(s), Distributor(s), Vendor (separate with `;`, `/` or `|`) |
| Supplier part number | Supplier Part Number, LCSC Part #, Digi-Key Part Number, Mouser Part Number, SKU (LCSC/Digi-Key/Mouser columns imply the supplier) |
| Alternates | Alternate, Alternate MPN, Second source |
| Lead time | Lead time, Lead time (weeks), Lead time (days), Factory lead time (`84 days`, `3 months` also work) |
| Stock | Stock, In stock, Available, Inventory |
| Lifecycle | Lifecycle, Lifecycle status, Part status (Active, NRND, EOL / Last time buy, Obsolete) |
| Unit price | Unit price, Price, Cost (currency symbol or code is kept) |
| Do not place | DNP, Do not place, Populate / Fitted (No = DNP) |

Save Excel BOMs as CSV first. Attachments up to 2 MB are read; the newest file whose name mentions "bom"
wins, and a BOM pasted in the panel after the newest attachment takes priority.

## Rules

Settings per project (project page): long lead-time threshold (default 8 weeks), receiving and kitting
buffer (7 days), attrition / spares (5%), default build quantity (10). The build date is the issue's due
date unless set in the panel.

| Severity | Rule |
|---|---|
| Critical | Obsolete part; order-by date (build date - lead time - buffer) already passed |
| High | Lead time at or over the threshold (when stock does not cover the build); end-of-life / last-time-buy; stock below what the build needs; no supplier; order-by date within 7 days |
| Medium | Single source with no approved alternate; NRND; pre-production part; no MPN |
| Low | Stock covers the build with less than 2x margin; no lead-time or stock data |

Each part's readiness is 1 (clear), 0.95 (low), 0.8 (medium), 0.4 (high) or 0 (critical); the score is the
average over placed parts. Any critical part means BLOCKED; any high part or a score of 80 or less (every part
at medium risk or worse) means AT RISK. A BOM with no supplier, lead time, stock or lifecycle columns is not
scored: its verdict is NO DATA, with a note on which columns to add.

## Project structure

```
manifest.yml                 Forge modules, permissions, runtime
src/index.js                 Function entry points
src/resolvers/index.js       UI Kit resolvers (panel, project page)
src/actions/                 Rovo action handlers + input resolution
src/services/                Jira client, KVS store, BuildReady service, Forge wiring
src/core/                    Pure logic: CSV, BOM parser, risk engine, ADF, sub-task planner, roll-up
src/frontend/                UI Kit issue panel and project page (React)
skills/bom-readiness/        Reusable Rovo skill
samples/                     Two example BOMs (illustrative data)
test/                        node:test unit tests with fake Jira and fake KVS
docs/                        Architecture, Devpost text, video script, open items
```

## Limitations and what's next

- Lead time, stock and lifecycle come from the BOM's own columns (most distributor and EDA exports include
  them). Next: optional live data from a distributor API through Forge egress or Forge Remote.
- `.xlsx` files are not read yet; export as CSV.
- One project re-scan checks up to 10 issues (the agent's action up to 10, JQL-filtered) to stay within
  function time limits.
- Sub-task creation is capped at 50 parts per run (Jira's bulk limit); run it again for the rest.

The sample BOMs use real part numbers, but their lead times, stock and prices are made up for the demo.
