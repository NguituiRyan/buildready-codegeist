import Resolver from '@forge/resolver';
import { getService, toErrorPayload, rethrowPlatformError } from '../services/forgeContext.js';
import { issueKeyFrom, projectKeyFrom } from './context.js';

const resolver = new Resolver();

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
    const [last, options, dueDate, hasPastedBom] = await Promise.all([
      svc.getLastResult(issueKey),
      svc.getIssueOptions(issueKey),
      svc.getIssueDueDate(issueKey).catch((e) => {
        rethrowPlatformError(e);
        return null;
      }),
      svc.hasPastedBom(issueKey),
    ]);
    return { issueKey, last: last || null, options, dueDate, hasPastedBom };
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

resolver.define('analyzeSample', (req) =>
  safely(() => getService().analyzeIssue(issueKeyFrom(req), { sample: req.payload.sample, buildQuantity: req.payload.buildQuantity, buildDate: req.payload.buildDate })),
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
  safely(() => getService().createPartSubtasks(issueKeyFrom(req), { scope: req.payload && req.payload.scope, sample: req.payload && req.payload.sample, buildQuantity: req.payload && req.payload.buildQuantity, buildDate: req.payload && req.payload.buildDate })),
);

resolver.define('postComment', (req) => safely(() => getService().postReadinessComment(issueKeyFrom(req))));

resolver.define('getDashboard', (req) => safely(() => getService().projectDashboard(projectKeyFrom(req))));

resolver.define('rescanProject', (req) => safely(() => getService().projectReadiness(projectKeyFrom(req), { jql: req.payload && req.payload.jql, prune: true })));

resolver.define('saveSettings', (req) => safely(() => getService().saveSettings(projectKeyFrom(req), (req.payload && req.payload.settings) || {})));

export const handler = resolver.getDefinitions();
