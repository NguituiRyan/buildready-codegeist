# Demo video script: BuildReady (target 3:45, hard limit under 5:00)

Codegeist rules: the video must be **under five minutes** (judges may stop watching at five), **public on
YouTube**, linked in the Devpost form, show the app **working in Jira** (not slides only), and explain how it
uses Forge and the bonus-prize feature (Rovo agent). No copyrighted music or third-party trademarks without
permission; record your own voice, use no music or royalty-free music you have the rights to.

## Before you record

- Deploy and install the app on your Codegeist development site (README steps 1-9).
- Project `HW` with two issues:
  - `HW-1` "Flood sensor node rev B: pilot build of 25 units", due date about 8 weeks from the recording day,
    `samples/esp32-sensor-node-bom.csv` attached, no sub-tasks yet.
  - `HW-2` "LoRa gateway rev A", due date about 5 months ahead, `samples/lora-gateway-bom.csv` attached.
- Run **Check BOM** once on `HW-2` so the project page has two rows. Leave `HW-1` unchecked so the first check
  happens on camera.
- Browser at 1080p, zoom 110-125%, notifications off. Have `manifest.yml` open in an editor for the Forge part.
- Do a dry run: the verdict and counts on screen depend on the recording date, so read them off the screen
  rather than from this script.

## Script

| Time | On screen | Say |
|---|---|---|
| 0:00-0:20 | Title card: "BuildReady: is your hardware build ready?" then a photo or clip of your own board (optional) | "I build ESP32 and LoRa sensor hardware. Our builds rarely slip because of code. They slip because a sensor has a 26-week lead time, or a part went end-of-life, and we find out when we try to order. BuildReady catches that in Jira, months earlier." |
| 0:20-0:40 | Jira issue HW-1, scroll to the attached CSV | "Here's a real-world BOM for our flood sensor node, exported from our EDA tool and attached to the Jira issue for a pilot build of 25 units. The due date is the build date." |
| 0:40-1:20 | Open the BuildReady BOM check panel, type 25, choose Check BOM. Show verdict, score, donut chart | "BuildReady finds the header row by itself, understands KiCad, Altium, JLCPCB, Digi-Key and Mouser columns, and checks every part with 13 rules. This build is [BLOCKED], readiness [score] out of 100: [N] critical parts." |
| 1:20-1:50 | Risks tab: point at SHT21, BME280, the single-source and no-supplier rows; then Next steps tab | "Every risk has a reason and a date. The SHT21 is obsolete. The BME280 has a 26-week lead time and no stock, so the order-by date has already passed. These are single source with no alternate, and the antenna has no supplier at all. Next steps tell the team exactly what to do." |
| 1:50-2:20 | Choose Track risky parts as sub-tasks; refresh; open one [BOM] sub-task | "One click turns the risks into tracked work: a sub-task per risky part, created in a single bulk call, with the sourcing facts, the risks and a definition of done. If I run it again, nothing is duplicated." |
| 2:20-2:35 | Choose Post readiness check; scroll to the comment | "And the readiness check goes on the issue as a comment, so the whole team sees it." |
| 2:35-3:05 | Rovo Chat, choose BuildReady agent. Type: "Is the BOM on HW-1 ready for the build? Which parts should we order first?" | "BuildReady is also a Rovo agent. It calls the same engine through Forge actions, so it gives the same answer, and it only reports what the BOM says." |
| 3:05-3:25 | Ask: "Is project HW ready to build?" Then cut to the Build readiness project page | "It can check a whole project or sprint. HW-1 is blocked, the gateway is ready, and the earliest order-by date is right here. The same view lives on the project page, with the team's own rules for lead-time threshold, buffer and attrition." |
| 3:25-3:45 | Editor: manifest.yml (jira:issuePanel, jira:projectPage, rovo:agent, action x4, rovo:skill, scopes) then terminal running `npm test` | "Under the hood: a Forge app on Node 22 with UI Kit, Forge storage, four Rovo actions and a reusable Rovo skill for the Best Agents prize. Every Jira call runs as the user, nothing leaves Atlassian, and the core logic has 48 unit tests." |
| 3:45-4:00 | Back to HW-1 panel; end card with app name | "BuildReady: know your hardware build is ready before build day. Thanks for watching." |

## After recording

- Trim dead time; keep it under 5:00 (aim for 4:00 or less).
- Upload to YouTube as **Public**, title "BuildReady: hardware BOM readiness for Jira + Rovo (Codegeist 2026)",
  and paste the link into the Devpost form.
- Replace the [bracketed] numbers in the narration with what the screen actually showed.
