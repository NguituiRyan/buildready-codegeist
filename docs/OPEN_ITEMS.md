# Open items: what's left before submitting BuildReady

Deadline: **Tuesday, December 22, 2026, 12:00 PM PST = 11:00 PM Nairobi time (EAT)**. You can keep editing the
Devpost entry until then. Upload the video early.

## Steps only you can do (in order)

1. Register for Codegeist 2026 on Devpost if you have not already, and read the official rules yourself
   (https://codegeist2026.devpost.com/rules). Entry and acceptance of the rules are yours to do.
2. Create or use your Atlassian account, create an API token, install the Forge CLI and run `forge login`.
3. Run `forge site provision` to get the free, Rovo-enabled Codegeist development site (not a normal cloud trial;
   the organisers say Rovo may be missing on trials). Check Jira works and Rovo Chat opens.
4. In this folder: `npm install`, `forge register buildready`, `forge lint` (fix anything it reports),
   `npm test`, `forge deploy`, `forge install --product jira --demo-site` (or `--site <site>.atlassian.net`).
5. Test everything in README "How to test it > In Jira", including the Rovo agent. Note what breaks
   (see "Not confirmed" below) and fix it, or tell me what you see.
6. `forge deploy -e production`, then in the developer console: Distribution > Edit > **Sharing** > choose Jira >
   save. Copy the **installation link** and the **App ID**.
7. Test the installation link yourself (ideally as a different admin or on a second site) from a clean state.
8. Record the video with `docs/DEMO_VIDEO_SCRIPT.md` (under 5 minutes), upload to YouTube as **Public**.
9. Optional: publish the source in a public repository so judges can download the sample BOMs; otherwise tell
   judges how to get `samples/esp32-sensor-node-bom.csv` (for example paste its contents into the panel).
10. Fill the Devpost form from `docs/SUBMISSION.md`: replace every [bracket] (installation link, App ID, video
    link, team, repository link, the personal sections). Choose the category **Apps for Specialized
    Industries** and the bonus **Best Agents**. Submit before the deadline.
11. Put your name in `LICENSE` (it says [copyright holder]).

## Confirmed from the official pages (read December 17, 2026)

Pages read: https://codegeist2026.devpost.com/ , https://codegeist2026.devpost.com/rules ,
https://codegeist2026.devpost.com/resources , https://codegeist2026.devpost.com/updates , and Forge docs:
rovo-agent, rovo-action, rovo-skill, jira-issue-panel manifest references and "Distributing your Forge apps
for testing" on developer.atlassian.com.

- Build on Forge and integrate with at least one of Jira, Confluence, JSM, Bitbucket, Teamwork Graph or Rovo.
  BuildReady uses Jira and Rovo.
- Judging, stage 1 pass/fail (fits theme, uses the required APIs), stage 2 five equally weighted criteria:
  Technological Implementation, Design, Potential Impact, Innovation/Idea, Presentation. Ties broken in that order.
- Required: an installation link made via Forge sharing, with detailed install and test instructions; a demo
  video **under 5 minutes**, **public on YouTube**, showing the app working; a text description of features and
  how it meets the technology requirement; a category, and any bonus prizes. The organisers' checklist (Updates,
  "One week left") also asks for the **App ID from the Developer Console**.
- New projects must be newly created and not published before the submission period (Oct 27, 2026, 9:00 AM PT).
  BuildReady was written on Dec 17, 2026, so it qualifies as new.
- All materials in English. Entrants need a free Atlassian Cloud developer account/licence to use Forge.
- A submission can win one grand prize and one bonus prize. Best Agents requires `rovo:agent`,
  `rovo:agentConnector`, or reusable `rovo:skill` / `rovo:action` modules. BuildReady has a `rovo:agent`, four
  `action` modules and a `rovo:skill`.
- Eligibility: above the age of majority where you live; Kenya is **not** on the listed excluded countries
  (Belarus, Brazil, Crimea, Cuba, Iran, North Korea, Myanmar, Quebec, Russia, Sudan, Syria, and anywhere US
  sanctions bar). The list is "not limited to" those places, so if in doubt ask the organisers.
- Codegeist gives no credits for Forge LLM; BuildReady does not use Forge LLM (Rovo does the language part),
  so there is no usage cost.
- Only one active provisioned development site at a time; it lasts 90 days.
- Winners are announced on or around February 15, 2027; judging runs January 5 to February 3, 2027.

## Checks that passed here

- 48 unit tests pass (`npm test`, Node 22.23).
- The manifest passes the full schema validation of `@forge/manifest` from Forge CLI 16.2.0, run offline.
- 15 of the Forge CLI's 16 client-side lint rules passed offline with no issues (handler exports, storage
  module, deprecated APIs, permissions in manifest, etc.).
- The backend and both UI Kit frontends bundle without errors against the real `@forge/*` packages (checked with
  esbuild; Forge uses its own bundler at deploy time).
- `docs/architecture.svg` renders correctly.

## Not confirmed (could not be tested without an Atlassian site)

- **Nothing has been deployed or run on a real Atlassian site.** UI Kit rendering (DonutChart, DynamicTable,
  Tabs, DatePicker) and Rovo behaviour are unverified.
- `forge lint` itself needs `forge login`, so it was not run. Its **permission linter** (which checks the Jira
  API calls against the scopes) could not run offline: it downloads API specs from developer.atlassian.com,
  which the network here blocks. Run `forge lint` after logging in; if it asks for extra scopes, add them to
  `manifest.yml` under `permissions.scopes`.
- **Attachment download**: the app reads CSV attachments through `GET /rest/api/3/attachment/content/{id}` with
  `api.asUser().requestJira`. That endpoint answers with a redirect; I expect Forge to follow it, but did not
  verify. If attachments fail, the panel's paste box and a BOM table in the description still work; tell me and
  I will switch to another download approach.
- **Rovo context**: the actions read the current issue from `payload.context.jira.issueKey` when the user gives
  no key. The exact shape of that context was not verified; giving the issue key in the chat always works.
- Whether Rovo asks the user to confirm CREATE actions on its own. The agent's prompt tells it to ask first in
  any case.
- `rovo:skill` is a Preview module; if `forge deploy` rejects it on your site, remove the `rovo:skill` block and
  the `skills` folder (the agent and actions do not depend on it).
- `GET /rest/api/3/issue/createmeta/{project}/issuetypes` is used to find the sub-task type; on projects where it
  returns no sub-task type, the app shows "no sub-task issue type enabled".
- Function time limits: a project re-scan checks up to 10 issues in one call. On a slow site with big BOMs this
  could approach the limit; lower it in `src/services/buildReadyService.js` (`maxIssues`) if you see timeouts in
  `forge logs`.
- The icon is referenced as `resource:assets;icon.svg`; schema validation accepted it, but check it displays.

## Notes

- Nothing on any page read asked me to do anything; no instructions from web content were followed.
- The proxy here blocked developer.atlassian.com for shell tools (the docs were still read through the web
  reader), so the Forge permission linter could not run.
- The sample BOMs use real part numbers, but their lead times, stock and prices are invented for the demo.
  The README and the CSV say so.
