import { UserFacingError } from '../services/buildReadyService.js';

// Keys come only from the Forge context of the page the user is on, never from the frontend payload.
export function issueKeyFrom(req) {
  const key = req && req.context && req.context.extension && req.context.extension.issue && req.context.extension.issue.key;
  if (!key) throw new UserFacingError('Open BuildReady from a Jira issue.');
  return key;
}

export function projectKeyFrom(req) {
  const key = req && req.context && req.context.extension && req.context.extension.project && req.context.extension.project.key;
  if (!key) throw new UserFacingError('Open BuildReady from a Jira project.');
  return key;
}
