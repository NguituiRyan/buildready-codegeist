import test from 'node:test';
import assert from 'node:assert/strict';
import { analyzeBom, assessLine, DEFAULT_SETTINGS } from '../src/core/riskEngine.js';
import { parseBomText } from '../src/core/bomParser.js';
import { sampleBom } from './helpers.js';

const TODAY = new Date('2026-12-17T09:00:00Z');
const base = {
  line: 1, refs: ['U1'], mpn: 'PART-1', manufacturer: 'Acme', value: '', footprint: '', qtyPerUnit: 1,
  suppliers: ['Digi-Key', 'Mouser'], supplierPn: '', altMpns: [], leadTimeWeeks: 2, stock: 10000,
  lifecycle: 'active', unitPrice: 1, dnp: false,
};
const ctx = (over = {}) => ({ buildQuantity: 10, buildDate: null, today: TODAY, settings: { ...DEFAULT_SETTINGS }, ...over });
const codes = (l) => l.risks.map((r) => r.code);

test('a well-sourced active part in stock is clear', () => {
  const l = assessLine(base, ctx());
  assert.equal(l.level, 'ok');
  assert.equal(l.needQty, 11); // 10 units + 5% attrition, rounded up
});

test('flags single source, no source and missing MPN', () => {
  assert.deepEqual(codes(assessLine({ ...base, suppliers: ['LCSC'] }, ctx())), ['SINGLE_SOURCE']);
  assert.equal(assessLine({ ...base, suppliers: ['LCSC'], altMpns: ['ALT-1'] }, ctx()).level, 'ok');
  assert.ok(codes(assessLine({ ...base, suppliers: [] }, ctx())).includes('NO_SOURCE'));
  assert.ok(codes(assessLine({ ...base, mpn: '' }, ctx())).includes('MISSING_MPN'));
});

test('lifecycle risks escalate correctly', () => {
  assert.equal(assessLine({ ...base, lifecycle: 'obsolete' }, ctx()).level, 'critical');
  assert.equal(assessLine({ ...base, lifecycle: 'eol' }, ctx()).level, 'high');
  assert.equal(assessLine({ ...base, lifecycle: 'nrnd' }, ctx()).level, 'medium');
});

test('long lead time only matters when stock does not cover the build', () => {
  assert.equal(assessLine({ ...base, leadTimeWeeks: 20, stock: 10000 }, ctx()).level, 'ok');
  const short = assessLine({ ...base, leadTimeWeeks: 20, stock: 5 }, ctx());
  assert.deepEqual(codes(short).sort(), ['LONG_LEAD', 'STOCK_SHORT']);
});

test('works out order-by dates against the build date', () => {
  const late = assessLine({ ...base, leadTimeWeeks: 12, stock: 0 }, ctx({ buildDate: new Date('2027-02-15T00:00:00Z') }));
  assert.equal(late.orderBy, '2026-11-16'); // 2027-02-15 minus 12 weeks (84 days) minus the 7-day buffer
  assert.ok(codes(late).includes('MISSES_BUILD_DATE'));
  assert.equal(late.level, 'critical');

  const soon = assessLine({ ...base, leadTimeWeeks: 4, stock: 0 }, ctx({ buildDate: new Date('2027-01-25T00:00:00Z') }));
  assert.equal(soon.orderBy, '2026-12-21');
  assert.ok(codes(soon).includes('ORDER_NOW'));

  const fine = assessLine({ ...base, leadTimeWeeks: 4, stock: 0 }, ctx({ buildDate: new Date('2027-06-01T00:00:00Z') }));
  assert.ok(!codes(fine).includes('ORDER_NOW') && !codes(fine).includes('MISSES_BUILD_DATE'));
});

test('thin stock and unknown availability are low risks', () => {
  assert.deepEqual(codes(assessLine({ ...base, stock: 15 }, ctx())), ['STOCK_THIN']);
  assert.deepEqual(codes(assessLine({ ...base, stock: null, leadTimeWeeks: null }, ctx())), ['UNKNOWN_AVAILABILITY']);
});

test('DNP lines are skipped', () => {
  const l = assessLine({ ...base, dnp: true, lifecycle: 'obsolete' }, ctx());
  assert.equal(l.level, 'dnp');
  assert.equal(l.risks.length, 0);
});

test('analyses the sample BOM end to end', () => {
  const { lines } = parseBomText(sampleBom());
  const a = analyzeBom(lines, { buildQuantity: 25, buildDate: '2027-02-15', today: TODAY });
  assert.equal(a.summary.verdict, 'BLOCKED');
  assert.equal(a.summary.activeLines, 14);
  assert.equal(a.summary.dnpLines, 1);
  assert.equal(a.summary.longestLeadWeeks, 26);
  assert.ok(a.summary.score > 0 && a.summary.score < 80);
  assert.equal(a.topRisks[0].level, 'critical');
  assert.ok(a.recommendations.some((r) => r.includes('SHT21')));
  assert.equal(a.summary.firstOrderBy, '2026-08-10'); // BME280: 26 weeks before the build, minus buffer
});

test('verdicts: READY, AT_RISK and NO_DATA', () => {
  assert.equal(analyzeBom([base], { today: TODAY }).summary.verdict, 'READY');
  assert.equal(analyzeBom([{ ...base, lifecycle: 'eol' }], { today: TODAY }).summary.verdict, 'AT_RISK');
  assert.equal(analyzeBom([], { today: TODAY }).summary.verdict, 'NO_DATA');
});

test('respects project settings and estimates cost', () => {
  const strict = analyzeBom([{ ...base, leadTimeWeeks: 5, stock: 0 }], { today: TODAY, settings: { leadTimeThresholdWeeks: 4 } });
  assert.ok(strict.lines[0].risks.some((r) => r.code === 'LONG_LEAD'));
  const a = analyzeBom([{ ...base, unitPrice: 2.5 }], { buildQuantity: 4, today: TODAY, settings: { attritionPercent: 0 } });
  assert.equal(a.summary.estimatedCost, 10);
  assert.ok(a.recommendations.some((r) => /due date/.test(r)));
});

test('plain KiCad BOM warns once about missing sourcing columns', () => {
  const parsed = parseBomText('Reference,Value,Footprint,Qty\nR1,10k,0402,1\nC1,100n,0402,1');
  const result = analyzeBom(parsed.lines, { columns: parsed.columns, today: TODAY });
  assert.deepEqual(result.warnings, ['No sourcing data in this BOM: add supplier, lead time and stock columns to score readiness']);
  assert.equal(result.summary.counts.high, 0);
  assert.ok(result.lines.every((line) => line.risks.some((risk) => risk.code === 'MISSING_MPN')));
});

test('a BOM with no sourcing columns is NO_DATA, not READY', () => {
  const parsed = parseBomText('Reference,Value,Footprint,Qty\nR1,10k,0402,1\nC1,100n,0402,1');
  const s = analyzeBom(parsed.lines, { columns: parsed.columns, today: TODAY }).summary;
  assert.equal(s.verdict, 'NO_DATA');
  assert.equal(s.score, 0);
  // Without the column list the same BOM is detected from its (empty) sourcing fields.
  assert.equal(analyzeBom(parsed.lines, { today: TODAY }).summary.verdict, 'NO_DATA');
});

test('every line at medium risk is AT_RISK; a clean BOM stays READY 100', () => {
  const allMedium = analyzeBom([{ ...base, suppliers: ['LCSC'] }, { ...base, line: 2, mpn: 'PART-2', lifecycle: 'nrnd' }], { today: TODAY });
  assert.equal(allMedium.summary.counts.medium, 2);
  assert.equal(allMedium.summary.score, 80);
  assert.equal(allMedium.summary.verdict, 'AT_RISK');
  const clean = analyzeBom([base, { ...base, line: 2, mpn: 'PART-2' }], { today: TODAY }).summary;
  assert.equal(clean.verdict, 'READY');
  assert.equal(clean.score, 100);
});

test('needed quantity ignores floating-point noise before rounding up', () => {
  const settings = { ...DEFAULT_SETTINGS, attritionPercent: 10 };
  assert.equal(assessLine({ ...base, qtyPerUnit: 1 }, ctx({ buildQuantity: 100, settings })).needQty, 110); // 110.00000000000001 in floats
  assert.equal(assessLine({ ...base, qtyPerUnit: 1 }, ctx({ buildQuantity: 25 })).needQty, 27); // 26.25 still rounds up
});
