import Resolver from '@forge/resolver';
import { getService, toErrorPayload } from '../services/forgeContext.js';

const resolver = new Resolver();

const issueKeyFrom = (req) => (req.payload && req.payload.issueKey) || req.context.extension?.issue?.key;
const projectKeyFrom = (req) => (req.payload && req.payload.projectKey) || req.context.extension?.project?.key;

async function safely(fn) {
  try {
    return { ok: true, data: await fn() };
  } catch (e) {
    return toErrorPayload(e);
  }
}

resolver.define('getPanelState', (req) =>
  safely(async () => {
    const svc = getService();
    const issueKey = issueKeyFrom(req);
    const [last, options] = await Promise.all([svc.getLastResult(issueKey), svc.getIssueOptions(issueKey)]);
    return { issueKey, last: last || null, options };
  }),
);

resolver.define('analyze', (req) =>
  safely(async () => {
    const svc = getService();
    const issueKey = issueKeyFrom(req);
    const { buildQuantity, buildDate } = req.payload || {};
    if (buildQuantity || buildDate) await svc.saveIssueOptions(issueKey, { buildQuantity, buildDate });
    return svc.analyzeIssue(issueKey);
  }),
);

resolver.define('savePastedBom', (req) =>
  safely(async () => {
    const svc = getService();
    const issueKey = issueKeyFrom(req);
    await svc.savePastedBom(issueKey, req.payload.text);
    return svc.analyzeIssue(issueKey);
  }),
);

resolver.define('clearPastedBom', (req) => safely(() => getService().clearPastedBom(issueKeyFrom(req))));

resolver.define('createSubtasks', (req) =>
  safely(() => getService().createPartSubtasks(issueKeyFrom(req), { scope: req.payload && req.payload.scope })),
);

resolver.define('postComment', (req) => safely(() => getService().postReadinessComment(issueKeyFrom(req))));

resolver.define('getDashboard', (req) => safely(() => getService().projectDashboard(projectKeyFrom(req))));

resolver.define('rescanProject', (req) => safely(() => getService().projectReadiness(projectKeyFrom(req), { jql: req.payload && req.payload.jql })));

resolver.define('saveSettings', (req) => safely(() => getService().saveSettings(projectKeyFrom(req), req.payload.settings || {})));

export const handler = resolver.getDefinitions();
