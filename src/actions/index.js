/**
 * Rovo action handlers. Each receives the action inputs at the top level of
 * the payload, plus payload.context (cloudId, moduleKey and, when the chat
 * was opened from an issue, context.jira.issueKey).
 */
import { getService, toErrorPayload } from '../services/forgeContext.js';
import { analysisForAgent, subtasksForAgent, projectForAgent } from '../core/agentFormat.js';
import { resolveIssueKey, resolveProjectKey } from './inputs.js';

async function run(fn) {
  try {
    return await fn();
  } catch (e) {
    const err = toErrorPayload(e);
    return { error: err.error };
  }
}

export const analyzeBomAction = (payload) =>
  run(async () => {
    const issueKey = resolveIssueKey(payload);
    const buildQuantity = payload.buildQuantity ? Number(payload.buildQuantity) : undefined;
    const result = await getService().analyzeIssue(issueKey, { buildQuantity });
    return analysisForAgent(result);
  });

export const createPartSubtasksAction = (payload) =>
  run(async () => {
    const issueKey = resolveIssueKey(payload);
    const scope = String(payload.scope || 'risky').toLowerCase() === 'all' ? 'all' : 'risky';
    return subtasksForAgent(await getService().createPartSubtasks(issueKey, { scope }));
  });

export const postReadinessCheckAction = (payload) =>
  run(async () => {
    const issueKey = resolveIssueKey(payload);
    const res = await getService().postReadinessComment(issueKey);
    return { ...res, message: `Posted the build-readiness check on ${res.issueKey} as a comment.` };
  });

export const projectReadinessAction = (payload) =>
  run(async () => {
    const projectKey = resolveProjectKey(payload);
    return projectForAgent(await getService().projectReadiness(projectKey, { jql: payload.jql }));
  });
