import test from 'node:test';
import assert from 'node:assert/strict';
import { parseCsv, detectDelimiter } from '../src/core/csv.js';

test('parses quoted fields with commas, escaped quotes and CRLF', () => {
  const rows = parseCsv('a,b,c\r\n"1,2","say ""hi""",3\r\n\r\n');
  assert.deepEqual(rows, [['a', 'b', 'c'], ['1,2', 'say "hi"', '3']]);
});

test('strips a UTF-8 byte-order mark', () => {
  assert.deepEqual(parseCsv('\uFEFFRef,Qty\nR1,1'), [['Ref', 'Qty'], ['R1', '1']]);
});

test('detects semicolon and tab delimiters', () => {
  assert.equal(detectDelimiter('Ref;MPN;Qty\nR1;RC0402;1'), ';');
  assert.equal(detectDelimiter('Ref\tMPN\tQty\nR1\tRC0402\t1'), '\t');
  assert.deepEqual(parseCsv('Ref;Value\nC1;"1,5pF"'), [['Ref', 'Value'], ['C1', '1,5pF']]);
});

test('handles a quoted field that spans lines', () => {
  const rows = parseCsv('Ref,Note\nU1,"line one\nline two"');
  assert.equal(rows[1][1], 'line one\nline two');
});
