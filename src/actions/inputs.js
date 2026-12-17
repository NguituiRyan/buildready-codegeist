import { UserFacingError } from '../services/buildReadyService.js';

/** Read the issue/project the user means from Rovo action inputs or the chat context. */
export function resolveIssueKey(payload = {}) {
  const fromInput = payload.issueKey && String(payload.issueKey).trim();
  const fromContext = payload.context && payload.context.jira && payload.context.jira.issueKey;
  const key = fromInput || fromContext;
  if (!key) throw new UserFacingError('Which Jira issue has the BOM? Give me an issue key such as HW-42.');
  return key;
}

export function resolveProjectKey(payload = {}) {
  const fromInput = payload.projectKey && String(payload.projectKey).trim();
  const ctx = (payload.context && payload.context.jira) || {};
  const fromContext = ctx.projectKey || (ctx.issueKey ? String(ctx.issueKey).split('-')[0] : null);
  const key = fromInput || fromContext;
  if (!key) throw new UserFacingError('Which Jira project should I check? Give me a project key such as HW.');
  return key;
}
