import test from 'node:test';
import assert from 'node:assert/strict';
import { parseBomText } from '../src/core/bomParser.js';
import { analyzeBom } from '../src/core/riskEngine.js';
import { readinessCommentAdf, partSubtaskDescriptionAdf } from '../src/core/adf.js';
import { planSubtasks, subtaskSummary, partKeyFromSummary, MAX_SUBTASKS_PER_RUN, subtaskFieldOptions } from '../src/core/subtaskPlanner.js';
import { rollupProject } from '../src/core/rollup.js';
import { formatMoney } from '../src/core/format.js';
import { sampleBom } from './helpers.js';

const TODAY = new Date('2026-12-17T09:00:00Z');
const analysis = () => analyzeBom(parseBomText(sampleBom()).lines, { buildQuantity: 25, buildDate: '2027-02-15', today: TODAY });

/** Minimal structural ADF check: known node types, text nodes have text, tables hold rows of cells. */
function assertValidAdf(node, parent = null) {
  const allowed = new Set(['doc', 'paragraph', 'text', 'heading', 'panel', 'status', 'table', 'tableRow', 'tableHeader', 'tableCell', 'bulletList', 'listItem']);
  assert.ok(allowed.has(node.type), `unexpected node ${node.type}`);
  if (node.type === 'text') assert.ok(typeof node.text === 'string' && node.text.length > 0, 'empty text node');
  if (node.type === 'tableRow') assert.equal(parent.type, 'table');
  if (node.type === 'tableCell' || node.type === 'tableHeader') assert.equal(parent.type, 'tableRow');
  if (node.type === 'listItem') assert.equal(parent.type, 'bulletList');
  for (const c of node.content || []) assertValidAdf(c, node);
}

test('readiness comment is valid ADF with verdict, table and next steps', () => {
  const doc = readinessCommentAdf(analysis(), { sourceName: 'bom.csv' });
  assert.equal(doc.type, 'doc');
  assert.equal(doc.version, 1);
  assertValidAdf(doc);
  const panel = doc.content.find((n) => n.type === 'panel');
  assert.equal(panel.attrs.panelType, 'error');
  const table = doc.content.find((n) => n.type === 'table');
  assert.equal(table.content.length, 10); // header + the 9 risky parts
  assert.match(JSON.stringify(doc), /bom\.csv/);
});

test('sub-task description is valid ADF', () => {
  const a = analysis();
  const line = a.lines.find((l) => l.mpn === 'BME280');
  const doc = partSubtaskDescriptionAdf(line, a);
  assertValidAdf(doc);
  assert.match(JSON.stringify(doc), /26 weeks/);
});

test('plans sub-tasks for risky parts only, or every part', () => {
  const a = analysis();
  const opts = { parentKey: 'HW-1', projectKey: 'HW', subtaskTypeId: '10003', fieldOptions: { dueDate: false, labels: true, priorityByLevel: {} } };
  const risky = planSubtasks(a, opts);
  assert.equal(risky.toCreate.length, 9); // 5 critical + 2 high + 2 medium
  const all = planSubtasks(a, { ...opts, scope: 'all' });
  assert.equal(all.toCreate.length, 14); // every non-DNP line
  const f = risky.toCreate[0].fields;
  assert.deepEqual(f.parent, { key: 'HW-1' });
  assert.deepEqual(f.issuetype, { id: '10003' });
  assert.ok(f.labels.includes('buildready'));
  assert.ok(f.summary.startsWith('[BOM] '));
});

test('does not duplicate parts that already have a sub-task', () => {
  const a = analysis();
  const existing = [subtaskSummary(a.lines.find((l) => l.mpn === 'BME280'))];
  const plan = planSubtasks(a, { parentKey: 'HW-1', projectKey: 'HW', subtaskTypeId: '1', existingSummaries: existing });
  assert.deepEqual(plan.skippedExisting, ['BME280']);
  assert.ok(!plan.toCreate.some((p) => p.part === 'BME280'));
});

test('summary round-trips to a part key', () => {
  assert.equal(partKeyFromSummary('[BOM] SX1262IMLTRT x27 (critical risk)'), 'SX1262IMLTRT');
  assert.equal(partKeyFromSummary('Order parts'), null);
});

test('caps one run at the Jira bulk-create limit', () => {
  const lines = Array.from({ length: 60 }, (_, i) => ({
    line: i + 1, refs: [], mpn: `P${i}`, manufacturer: '', value: '', footprint: '', qtyPerUnit: 1, suppliers: [],
    supplierPn: '', altMpns: [], leadTimeWeeks: null, stock: null, lifecycle: 'active', unitPrice: null, dnp: false,
  }));
  const a = analyzeBom(lines, { today: TODAY });
  const plan = planSubtasks(a, { parentKey: 'HW-1', projectKey: 'HW', subtaskTypeId: '1' });
  assert.equal(plan.toCreate.length, MAX_SUBTASKS_PER_RUN);
  assert.equal(plan.skippedOverLimit.length, 10);
});

test('rolls issues up into a project verdict', () => {
  const r = rollupProject([
    { issueKey: 'HW-1', record: { verdict: 'READY', score: 95, counts: { critical: 0, high: 0 }, firstOrderBy: '2027-01-10' } },
    { issueKey: 'HW-2', record: { verdict: 'BLOCKED', score: 40, counts: { critical: 2, high: 1 }, firstOrderBy: '2026-12-20' } },
    { issueKey: 'HW-3', error: 'No readable BOM' },
  ]);
  assert.equal(r.verdict, 'BLOCKED');
  assert.equal(r.issues[0].issueKey, 'HW-2');
  assert.equal(r.averageScore, 68);
  assert.equal(r.criticalParts, 2);
  assert.equal(r.earliestOrderBy, '2026-12-20');
  assert.equal(r.counts.NO_DATA, 1);
});

test('formats money with symbols and ISO codes', () => {
  assert.equal(formatMoney(759.1, '$'), '$759.10');
  assert.equal(formatMoney(12, 'KES'), '12.00 KES');
  assert.equal(formatMoney(null, '$'), null);
});

test('sub-task fields follow the create screen: due date and a priority per risk level', () => {
  assert.deepEqual(subtaskFieldOptions([]), { dueDate: false, labels: false, priorityByLevel: {} });
  assert.deepEqual(subtaskFieldOptions(null), { dueDate: false, labels: false, priorityByLevel: {} });
  const opts = subtaskFieldOptions([
    { fieldId: 'duedate' },
    { fieldId: 'priority', allowedValues: [{ id: '10000', name: 'Critical' }, { id: '1', name: 'Highest' }, { id: '2', name: 'High' }, { id: '3', name: 'Medium' }, { id: '4', name: 'Low' }] },
  ]);
  assert.equal(opts.dueDate, true);
  assert.deepEqual(opts.priorityByLevel.critical, { id: '10000' });
  assert.deepEqual(opts.priorityByLevel.high, { id: '2' });
  assert.deepEqual(opts.priorityByLevel.medium, { id: '3' });
  assert.deepEqual(opts.priorityByLevel.ok, { id: '4' });
});

test('a label that contains " x<digit>" is still recognised on re-runs', () => {
  const line = {
    line: 1, refs: ['C1'], mpn: '', manufacturer: '', value: 'Cap 10uF x5R', footprint: '', qtyPerUnit: 1, suppliers: ['LCSC'],
    supplierPn: '', altMpns: [], leadTimeWeeks: 2, stock: 100000, lifecycle: 'active', unitPrice: null, dnp: false,
  };
  const opts = { parentKey: 'HW-1', projectKey: 'HW', subtaskTypeId: '1' };
  const first = planSubtasks(analyzeBom([line], { buildQuantity: 10, today: TODAY }), opts);
  assert.equal(first.toCreate.length, 1);
  const summary = first.toCreate[0].fields.summary;
  assert.equal(partKeyFromSummary(summary), 'CAP 10UF X5R');
  // A later run with a different build quantity (so a different "x<qty>") must not duplicate it.
  const again = planSubtasks(analyzeBom([line], { buildQuantity: 40, today: TODAY }), { ...opts, existingSummaries: [summary] });
  assert.equal(again.toCreate.length, 0);
  assert.deepEqual(again.skippedExisting, ['Cap 10uF x5R']);
});

test('labels are only set when the create screen has the labels field', () => {
  const a = analysis();
  const opts = { parentKey: 'HW-1', projectKey: 'HW', subtaskTypeId: '1' };
  assert.ok(planSubtasks(a, opts).toCreate.every((p) => !('labels' in p.fields)));
  const withLabels = planSubtasks(a, { ...opts, fieldOptions: subtaskFieldOptions([{ fieldId: 'labels' }]) });
  assert.deepEqual(withLabels.toCreate[0].fields.labels, ['buildready', `bom-risk-${withLabels.toCreate[0].level}`]);
});

test('a NO_DATA BOM is reported as not scored and left out of the project average', () => {
  const kicad = analyzeBom(parseBomText('Reference,Value,Footprint,Qty\nR1,10k,0402,1').lines, { today: TODAY });
  const doc = readinessCommentAdf(kicad);
  assertValidAdf(doc);
  assert.equal(doc.content.find((n) => n.type === 'panel').attrs.panelType, 'info');
  assert.match(JSON.stringify(doc), /Not scored/);
  const r = rollupProject([
    { issueKey: 'HW-1', record: { verdict: 'READY', score: 96, counts: { critical: 0, high: 0 } } },
    { issueKey: 'HW-2', record: { verdict: 'NO_DATA', score: 0, counts: { critical: 0, high: 0 } } },
  ]);
  assert.equal(r.averageScore, 96);
  assert.equal(r.verdict, 'READY');
});
