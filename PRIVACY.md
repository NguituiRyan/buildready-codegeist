# BuildReady privacy policy

Last updated: 21 December 2026

BuildReady is a Forge app for Jira. It checks hardware bills of materials (BOMs) for build readiness. This policy covers the app as distributed through its installation link.

## What BuildReady reads

- The Jira issue you open it on: its summary, description, due date, attachments (to read a BOM CSV) and sub-tasks.
- For the project page and the Rovo agent's sprint check, the issues in the project or JQL scope you choose.

It reads these through Atlassian's Forge APIs, with the scopes `read:jira-work` and `write:jira-work`.

## What BuildReady writes to Jira

It changes Jira only when you ask it to:

- sub-tasks for risky parts ("Track risky parts as sub-tasks", "Track every part")
- a readiness comment ("Post readiness check")

The Rovo agent asks for your confirmation before running either action.

## What BuildReady stores

BuildReady uses Forge storage (`storage:app`), which Atlassian hosts. It stores only:

- the last readiness result for an issue (verdict, score, part-level risks)
- the build quantity and date you entered for an issue
- a BOM you pasted into the panel, until you clear it
- your project's rule settings (lead-time buffer, minimum stock cover)
- a one-line readiness summary per checked issue, for the project page

BuildReady does **not** store personal data. It keeps no names, email addresses or Atlassian account IDs.

## What leaves Atlassian

Nothing. BuildReady declares no external egress and calls no outside service. All processing runs on Atlassian's Forge platform, and no data is sent to the developer.

## Logs

Forge keeps app logs that the developer can use to troubleshoot errors. BuildReady logs only errors (for example, the error message Jira returned), not BOM contents or personal data. Site admins can turn off the developer's log access in admin.atlassian.com.

## Removing your data

When you uninstall BuildReady, Atlassian deletes its Forge storage for your site. Sub-tasks and comments it created stay in Jira as normal Jira content; you can delete them like any other.

## Contact

Questions or requests: open an issue at https://github.com/NguituiRyan/buildready-codegeist/issues
