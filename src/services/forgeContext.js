/**
 * Wires the service to the real Forge platform. Only this file (and the
 * resolver/action entry points) import Forge runtime packages, so all other
 * modules stay testable in plain Node.
 */
import api, { route, assumeTrustedRoute, isForgePlatformError } from '@forge/api';
import { kvs, WhereConditions } from '@forge/kvs';
import { createJiraClient, JiraError } from './jiraClient.js';
import { createStore } from './store.js';
import { createBuildReadyService, UserFacingError } from './buildReadyService.js';

export function getService() {
  // asUser(): every Jira read and write runs with the permissions of the person using the app.
  const jira = createJiraClient({ request: (path, opts) => api.asUser().requestJira(path, opts), route, trustedRoute: assumeTrustedRoute });
  const store = createStore({ kvs, beginsWith: WhereConditions.beginsWith });
  return createBuildReadyService({ jira, store });
}

/**
 * Forge platform errors (for example NeedsAuthenticationError from api.asUser() when the user has not allowed
 * access yet) must reach the platform so it can show its "Allow access" prompt: never swallow them.
 */
export function rethrowPlatformError(e) {
  if (e && typeof e === 'object' && isForgePlatformError(e)) throw e;
}

/** Turn an error into { ok: false, error } for the UI and Rovo; platform errors are rethrown. */
export function toErrorPayload(e) {
  rethrowPlatformError(e);
  if (e instanceof UserFacingError) return { ok: false, error: e.message };
  if (e instanceof JiraError) {
    const hint =
      e.status === 403 || e.status === 401
        ? 'You may not have permission for this in Jira.'
        : e.status === 404
          ? 'The issue or project was not found.'
          : 'Jira rejected the request.';
    console.error(`BuildReady Jira error ${e.status}: ${e.body}`);
    return { ok: false, error: `${hint} (HTTP ${e.status})` };
  }
  console.error('BuildReady unexpected error', e);
  return { ok: false, error: 'Something went wrong. Check the app logs with `forge logs`.' };
}
