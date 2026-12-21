import test from 'node:test';
import assert from 'node:assert/strict';
import { parseBomText, expandRefs, parseLeadTimeWeeks, normaliseLifecycle, rowsFromAdf, rowsToBom, lineLabel, parseNumber } from '../src/core/bomParser.js';
import { sampleBom } from './helpers.js';

test('reads the sample BOM, skipping the preamble rows', () => {
  const { lines, columns, currency } = parseBomText(sampleBom());
  assert.equal(lines.length, 15);
  assert.ok(columns.includes('mpn') && columns.includes('leadTime') && columns.includes('dnp'));
  assert.equal(currency, '$');
  const esp = lines[0];
  assert.equal(esp.mpn, 'ESP32-S3-WROOM-1-N8R8');
  assert.deepEqual(esp.suppliers, ['LCSC', 'Mouser']);
  assert.equal(esp.leadTimeWeeks, 12);
  assert.equal(esp.stock, 450);
  assert.equal(esp.unitPrice, 3.95);
  assert.equal(esp.value, 'Wi-Fi/BLE module, 8MB flash, 8MB PSRAM');
});

test('expands designator ranges and counts them when Qty is missing', () => {
  assert.deepEqual(expandRefs('R1-R4, R7'), ['R1', 'R2', 'R3', 'R4', 'R7']);
  const { lines } = parseBomText('Designator,MPN\n"C1, C2, C3",GRM155R71C104KA88D');
  assert.equal(lines[0].qtyPerUnit, 3);
});

test('understands JLCPCB/LCSC exports and implies the supplier', () => {
  const csv = 'Comment,Designator,Footprint,LCSC Part #\n10k,"R1,R2",0402,C25744\n';
  const { lines } = parseBomText(csv);
  assert.equal(lines[0].supplierPn, 'C25744');
  assert.deepEqual(lines[0].suppliers, ['LCSC']);
  assert.equal(lineLabel(lines[0]), 'C25744');
});

test('converts lead time in days and months to weeks', () => {
  assert.equal(parseLeadTimeWeeks('84 days'), 12);
  assert.equal(parseLeadTimeWeeks('14', 'Lead time (days)'), 2);
  assert.equal(parseLeadTimeWeeks('3 months'), 13);
  assert.equal(parseLeadTimeWeeks('12 wks'), 12);
  assert.equal(parseLeadTimeWeeks(''), null);
});

test('normalises lifecycle words', () => {
  assert.equal(normaliseLifecycle('Last Time Buy'), 'eol');
  assert.equal(normaliseLifecycle('NRND'), 'nrnd');
  assert.equal(normaliseLifecycle('Discontinued at Digi-Key'), 'obsolete');
  assert.equal(normaliseLifecycle('Active'), 'active');
  assert.equal(normaliseLifecycle(''), 'unknown');
});

test('treats Populate=No as DNP and DNP=yes as DNP', () => {
  const a = parseBomText('Ref,MPN,Populate\nR1,X,No\nR2,Y,Yes').lines;
  assert.deepEqual(a.map((l) => l.dnp), [true, false]);
  const b = parseBomText('Ref,MPN,DNP\nR1,X,yes\nR2,Y,').lines;
  assert.deepEqual(b.map((l) => l.dnp), [true, false]);
});

test('keeps slashes inside alternate MPNs but splits supplier lists on them', () => {
  const { lines } = parseBomText('MPN,Supplier,Alternate\nLM1117,Digi-Key/Mouser,LM1117IMP-3.3/NOPB; AMS1117-3.3');
  assert.deepEqual(lines[0].suppliers, ['Digi-Key', 'Mouser']);
  assert.deepEqual(lines[0].altMpns, ['LM1117IMP-3.3/NOPB', 'AMS1117-3.3']);
});

test('warns about duplicate MPNs and missing headers', () => {
  assert.match(parseBomText('MPN,Qty\nX1,1\nX1,2').warnings.join(' '), /appears on lines 1 and 2/);
  const bad = parseBomText('hello,world\n1,2');
  assert.equal(bad.lines.length, 0);
  assert.match(bad.warnings[0], /No BOM header row/);
});

const adfText = (t) => ({ type: 'paragraph', content: [{ type: 'text', text: t }] });
const adfCell = (t, header) => ({ type: header ? 'tableHeader' : 'tableCell', content: [adfText(t)] });

test('extracts a BOM table from an ADF description', () => {
  const doc = {
    type: 'doc',
    version: 1,
    content: [
      adfText('Rev C build'),
      {
        type: 'table',
        content: [
          { type: 'tableRow', content: ['MPN', 'Qty', 'Supplier'].map((t) => adfCell(t, true)) },
          { type: 'tableRow', content: ['BME280', '1', 'Mouser'].map((t) => adfCell(t)) },
        ],
      },
    ],
  };
  const rows = rowsFromAdf(doc);
  assert.deepEqual(rows[1], ['BME280', '1', 'Mouser']);
  assert.equal(rowsToBom(rows).lines[0].mpn, 'BME280');
});

test('extracts a BOM from an ADF code block', () => {
  const doc = { type: 'doc', version: 1, content: [{ type: 'codeBlock', content: [{ type: 'text', text: 'MPN,Qty\nSX1262IMLTRT,1' }] }] };
  assert.deepEqual(rowsFromAdf(doc), [['MPN', 'Qty'], ['SX1262IMLTRT', '1']]);
  assert.equal(rowsFromAdf({ type: 'doc', content: [adfText('no bom here')] }), null);
});

test('reads decimal commas in semicolon-delimited BOMs', () => {
  const csv = 'Designator;MPN;Qty;Supplier;Lead time (weeks);Stock;Unit price\nU1;PART-1;1;Mouser;2,5;1.200;0,08\nU2;PART-2;2;LCSC;4;50;1.234,50';
  const { lines } = parseBomText(csv);
  assert.equal(lines[0].leadTimeWeeks, 2.5);
  assert.equal(lines[0].stock, 1200);
  assert.equal(lines[0].unitPrice, 0.08);
  assert.equal(lines[1].qtyPerUnit, 2);
  assert.equal(lines[1].unitPrice, 1234.5);
});

test('a lone decimal comma is read as a decimal, a thousands comma is not', () => {
  const { lines } = parseBomText('MPN,Qty,Lead time,Stock,Price\nX1,1,"2,5","1,000","0,08"\nX2,1,3,"1,000,000",$1.25');
  assert.equal(lines[0].leadTimeWeeks, 2.5);
  assert.equal(lines[0].stock, 1000);
  assert.equal(lines[0].unitPrice, 0.08);
  assert.equal(lines[1].stock, 1000000);
  assert.equal(lines[1].unitPrice, 1.25);
  assert.equal(parseNumber('1.200', { decimalComma: true }), 1200);
  assert.equal(parseNumber('0.08', { decimalComma: true }), 0.08);
  assert.equal(parseNumber('-5'), -5);
  assert.equal(parseNumber('n/a'), null);
});
