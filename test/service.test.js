import test from 'node:test';
import assert from 'node:assert/strict';
import { createJiraClient, pickBomAttachment } from '../src/services/jiraClient.js';
import { createStore } from '../src/services/store.js';
import { createBuildReadyService, UserFacingError, buildProjectJql, toTime } from '../src/services/buildReadyService.js';
import { analysisForAgent, subtasksForAgent, projectForAgent } from '../src/core/agentFormat.js';
import { resolveIssueKey, resolveProjectKey } from '../src/actions/inputs.js';
import { fakeKvs, beginsWith, route, fakeJira, issue, sampleBom } from './helpers.js';

const NOW = new Date('2026-12-17T09:00:00Z');

function setup(jiraOpts) {
  const fj = fakeJira(jiraOpts);
  const kvs = fakeKvs();
  const svc = createBuildReadyService({
    jira: createJiraClient({ request: fj.request, route }),
    store: createStore({ kvs, beginsWith }),
    now: () => NOW,
  });
  return { svc, fj, kvs };
}

const withAttachment = () => ({
  issues: {
    'HW-1': issue('HW-1', {
      duedate: '2027-02-15',
      attachment: [
        { id: '9', filename: 'notes.txt', created: '2026-12-01T10:00:00.000+0300', size: 20 },
        { id: '10', filename: 'flood-node-BOM.csv', created: '2026-12-10T10:00:00.000+0300', size: 2000 },
      ],
    }),
  },
  attachments: { 10: sampleBom(), 9: 'not a bom' },
});

test('analyses the BOM attached to an issue and stores the result', async () => {
  const { svc, kvs } = setup(withAttachment());
  const r = await svc.analyzeIssue('hw-1');
  assert.equal(r.issueKey, 'HW-1');
  assert.equal(r.source.name, 'flood-node-BOM.csv');
  assert.equal(r.analysis.buildDate, '2027-02-15'); // from the issue due date
  assert.equal(r.analysis.buildQuantity, 10); // project default
  assert.equal(r.analysis.summary.verdict, 'BLOCKED');
  assert.ok(kvs.data.has('result:HW-1'));
  assert.equal(kvs.data.get('summary:HW:HW-1').verdict, 'BLOCKED');
});

test('saved per-issue options and overrides change the build quantity', async () => {
  const { svc } = setup(withAttachment());
  await svc.saveIssueOptions('HW-1', { buildQuantity: 25 });
  assert.equal((await svc.analyzeIssue('HW-1')).analysis.buildQuantity, 25);
  assert.equal((await svc.analyzeIssue('HW-1', { buildQuantity: 3 })).analysis.buildQuantity, 3);
});

test('falls back to a BOM table in the description', async () => {
  const description = {
    type: 'doc',
    version: 1,
    content: [{ type: 'codeBlock', content: [{ type: 'text', text: 'MPN,Qty,Supplier,Lifecycle\nSHT21,1,Mouser,Obsolete' }] }],
  };
  const { svc } = setup({ issues: { 'HW-2': issue('HW-2', { description }) } });
  const r = await svc.analyzeIssue('HW-2');
  assert.equal(r.source.type, 'description');
  assert.equal(r.analysis.summary.verdict, 'BLOCKED');
});

test('a BOM pasted after the attachment was added wins', async () => {
  const { svc } = setup(withAttachment());
  await svc.savePastedBom('HW-1', 'MPN,Qty,Supplier,Alternate,Stock\nRC0402FR-0710KL,1,LCSC,ALT,100000');
  const r = await svc.analyzeIssue('HW-1');
  assert.equal(r.source.type, 'pasted');
  assert.equal(r.analysis.summary.verdict, 'READY');
  await svc.clearPastedBom('HW-1');
  assert.equal((await svc.analyzeIssue('HW-1')).source.type, 'attachment');
});

test('explains when no BOM is found or the key is invalid', async () => {
  const { svc } = setup({ issues: { 'HW-3': issue('HW-3') } });
  await assert.rejects(() => svc.analyzeIssue('HW-3'), (e) => e instanceof UserFacingError && /No BOM found on HW-3/.test(e.message));
  await assert.rejects(() => svc.analyzeIssue('not a key'), UserFacingError);
});

test('creates part sub-tasks in one bulk call and is idempotent', async () => {
  const { svc, fj } = setup(withAttachment());
  const first = await svc.createPartSubtasks('HW-1');
  assert.equal(first.created.length, 9);
  assert.equal(fj.calls.filter((c) => c.url === '/rest/api/3/issue/bulk').length, 1);
  const bulk = fj.calls.find((c) => c.url === '/rest/api/3/issue/bulk').body;
  assert.equal(bulk.issueUpdates[0].fields.issuetype.id, '10003');
  const crits = bulk.issueUpdates.map((u) => u.fields).filter((f) => f.labels.includes('bom-risk-critical'));
  assert.ok(crits.length > 0 && crits.every((f) => f.priority && f.priority.id === '1'), 'critical parts get the Highest priority');
  assert.ok(crits.some((f) => /^\d{4}-\d{2}-\d{2}$/.test(f.duedate || '')), 'a part with a lead time gets its order-by date as due date');
  const meds = bulk.issueUpdates.map((u) => u.fields).filter((f) => f.labels.includes('bom-risk-medium'));
  assert.ok(meds.every((f) => f.priority.id === '3'));
  const second = await svc.createPartSubtasks('HW-1');
  assert.equal(second.created.length, 0);
  assert.equal(second.skippedExisting.length, 9);
  const all = await svc.createPartSubtasks('HW-1', { scope: 'all' });
  assert.equal(all.created.length, 5); // the remaining clear parts
});

test('reports parts Jira rejected', async () => {
  const { svc } = setup({ ...withAttachment(), bulkErrors: [1] });
  const r = await svc.createPartSubtasks('HW-1');
  assert.equal(r.created.length, 8);
  assert.equal(r.failed.length, 1);
  assert.match(r.failed[0].reason, /Summary rejected/);
});

test('refuses to run on a sub-task or a project without sub-tasks', async () => {
  const data = withAttachment();
  data.issues['HW-9'] = issue('HW-9', { issuetype: { subtask: true } });
  const { svc } = setup(data);
  await assert.rejects(() => svc.createPartSubtasks('HW-9'), /itself a sub-task/);
  const { svc: svc2 } = setup({ ...withAttachment(), subtaskTypeId: null });
  await assert.rejects(() => svc2.createPartSubtasks('HW-1'), /no sub-task issue type/);
});

test('posts the readiness comment as ADF', async () => {
  const { svc, fj } = setup(withAttachment());
  const r = await svc.postReadinessComment('HW-1');
  assert.equal(r.commentId, '5001');
  const call = fj.calls.find((c) => c.url === '/rest/api/3/issue/HW-1/comment');
  assert.equal(call.body.body.type, 'doc');
});

test('project readiness checks every issue and survives issues without a BOM', async () => {
  const data = withAttachment();
  data.issues['HW-4'] = issue('HW-4');
  const { svc, fj } = setup(data);
  const r = await svc.projectReadiness('hw');
  assert.equal(r.issuesChecked, 2);
  assert.equal(r.verdict, 'BLOCKED');
  assert.equal(r.issues.find((i) => i.issueKey === 'HW-4').verdict, 'NO_DATA');
  assert.match(fj.calls.find((c) => c.url === '/rest/api/3/search/jql').body.jql, /^project = "HW"/);
  const dash = await svc.projectDashboard('HW');
  assert.equal(dash.issuesChecked, 1);
  assert.equal(dash.settings.leadTimeThresholdWeeks, 8);
});

test('settings are validated before saving', async () => {
  const { svc } = setup(withAttachment());
  const s = await svc.saveSettings('HW', { leadTimeThresholdWeeks: '6', attritionPercent: 'lots', defaultBuildQuantity: 0 });
  assert.equal(s.leadTimeThresholdWeeks, 6);
  assert.equal(s.attritionPercent, 5);
  assert.equal(s.defaultBuildQuantity, 10);
});

test('JQL is scoped to the project and keeps ORDER BY', () => {
  assert.equal(buildProjectJql('HW', 'sprint in openSprints() order by rank'), 'project = "HW" AND (sprint in openSprints()) ORDER BY rank');
  assert.equal(buildProjectJql('HW', 'project = HW2 AND labels = bom'), 'project = HW2 AND labels = bom ORDER BY duedate ASC');
  assert.match(buildProjectJql('HW', ''), /attachments is not EMPTY/);
});

test('picks the newest BOM-looking text attachment and parses Jira timestamps', () => {
  const a = pickBomAttachment([
    { id: '1', filename: 'parts.csv', created: '2026-12-01T00:00:00.000+0000' },
    { id: '2', filename: 'bom-rev-c.csv', created: '2026-12-02T00:00:00.000+0000' },
    { id: '3', filename: 'photo.png', created: '2026-12-03T00:00:00.000+0000' },
  ]);
  assert.equal(a.id, '2');
  assert.equal(pickBomAttachment([{ filename: 'x.pdf' }]), null);
  assert.equal(toTime('2026-12-17T12:00:00.000+0300'), Date.parse('2026-12-17T09:00:00Z'));
});

test('agent views are compact and carry next steps', async () => {
  const { svc } = setup(withAttachment());
  const view = analysisForAgent(await svc.analyzeIssue('HW-1'));
  assert.equal(view.verdict, 'BLOCKED');
  assert.ok(view.topRisks.length <= 8);
  assert.ok(view.recommendedNextSteps.length > 0);
  assert.match(view.estimatedPartsCost, /^\$/);
  const st = subtasksForAgent(await svc.createPartSubtasks('HW-1'));
  assert.equal(st.createdCount, 9);
  const pr = projectForAgent(await svc.projectReadiness('HW'));
  assert.equal(pr.overallVerdict, 'BLOCKED');
});

test('Rovo inputs fall back to the issue the user is viewing', () => {
  assert.equal(resolveIssueKey({ context: { jira: { issueKey: 'HW-7' } } }), 'HW-7');
  assert.equal(resolveIssueKey({ issueKey: ' HW-8 ', context: { jira: { issueKey: 'HW-7' } } }), 'HW-8');
  assert.throws(() => resolveIssueKey({}), /Which Jira issue/);
  assert.equal(resolveProjectKey({ context: { jira: { issueKey: 'HW-7' } } }), 'HW');
  assert.throws(() => resolveProjectKey({}), /Which Jira project/);
});

test('saving one issue option keeps the others', async () => {
  const { svc } = setup(withAttachment());
  await svc.saveIssueOptions('HW-1', { buildQuantity: 25, buildDate: '2027-03-01' });
  await svc.saveIssueOptions('HW-1', { buildQuantity: 30 });
  assert.deepEqual(await svc.getIssueOptions('HW-1'), { buildQuantity: 30, buildDate: '2027-03-01' });
});

test('bundled samples analyze without Jira or storage writes and can explicitly create subtasks', async () => {
  const { svc, fj, kvs } = setup({ issues: { 'HW-3': issue('HW-3') } });
  for (const sample of ['esp32', 'lora']) {
    const r = await svc.analyzeIssue('HW-3', { sample, buildQuantity: 25 });
    assert.equal(r.source.sample, sample);
    assert.equal(r.analysis.buildQuantity, 25);
    assert.ok(r.analysis.lines.length);
  }
  assert.equal(kvs.data.size, 0);
  assert.ok(fj.calls.every((c) => !c.method || c.method === 'GET'));
  const made = await svc.createPartSubtasks('HW-3', { sample: 'esp32', scope: 'risky' });
  assert.ok(made.created.length > 0);
  const attached = setup(withAttachment());
  await assert.rejects(() => attached.svc.analyzeIssue('HW-1', { sample: 'esp32' }), /Remove the BOM attachment/);
});

test('attachment content handles direct and redirected responses', async () => {
  for (const redirect of [false, true]) {
    const calls = [];
    const client = createJiraClient({ route, request: async (path) => {
      calls.push(path);
      if (redirect && calls.length === 1) return { ok: false, status: 303, headers: { get: () => '/secure/attachment/10/bom.csv' } };
      return { ok: true, status: 200, headers: { get: () => null }, text: async () => 'MPN,Qty\nP1,1' };
    } });
    assert.equal(await client.getAttachmentText('10'), 'MPN,Qty\nP1,1');
    assert.equal(calls[0], '/rest/api/3/attachment/content/10?redirect=false');
    if (redirect) assert.equal(calls[1], '/secure/attachment/10/bom.csv');
  }
});
