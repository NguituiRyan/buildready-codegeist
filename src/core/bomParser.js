/**
 * Turns a bill of materials (CSV/TSV text, or rows taken from a Jira
 * description table) into normalised BOM lines.
 *
 * Works with the column names used by common EDA and sourcing exports:
 * KiCad, Altium, EasyEDA/JLCPCB (LCSC Part #), Octopart, Digi-Key and
 * Mouser carts, plus hand-made spreadsheets.
 */
import { parseCsv, detectDelimiter } from './csv.js';

/** Canonical field -> accepted header spellings (normalised: lowercase, alphanumerics only). */
export const HEADER_ALIASES = {
  refs: ['designator', 'designators', 'reference', 'references', 'refdes', 'ref', 'refs', 'referencedesignator', 'referencedesignators'],
  mpn: ['mpn', 'manufacturerpartnumber', 'manufacturerpn', 'mfrpartnumber', 'mfrpart', 'mfrpn', 'mfgpn', 'mfgpartnumber', 'partnumber', 'pn', 'partno', 'manufacturerpartno'],
  manufacturer: ['manufacturer', 'manufacturername', 'mfr', 'mfg', 'maker', 'brand'],
  value: ['value', 'comment', 'description', 'desc', 'partdescription', 'name', 'component'],
  footprint: ['footprint', 'package', 'case', 'packagecase'],
  qty: ['qty', 'quantity', 'qtyperboard', 'qtyper', 'quantityperboard', 'qtyperunit', 'count', 'perboard'],
  suppliers: ['supplier', 'suppliers', 'distributor', 'distributors', 'source', 'sources', 'vendor', 'vendors'],
  supplierPn: ['supplierpartnumber', 'supplierpn', 'supplierpart', 'lcscpart', 'lcscpartnumber', 'lcsc', 'lcscpartno', 'jlcpcbpart', 'digikeypartnumber', 'digikeypn', 'digikey', 'mouserpartnumber', 'mouserpn', 'mouser', 'sku', 'distributorpartnumber'],
  altMpn: ['alternate', 'alternates', 'alternatempn', 'altmpn', 'alternatepart', 'alternateparts', 'secondsource', 'substitute', 'alt'],
  leadTime: ['leadtime', 'leadtimeweeks', 'leadtimewks', 'leadtimew', 'leadtimedays', 'factoryleadtime', 'lt', 'ltweeks', 'leadweeks'],
  stock: ['stock', 'instock', 'available', 'availability', 'stockqty', 'qtyavailable', 'inventory', 'qtyinstock', 'quantityavailable'],
  lifecycle: ['lifecycle', 'lifecyclestatus', 'partstatus', 'status', 'productstatus', 'partlifecycle'],
  unitPrice: ['unitprice', 'price', 'unitcost', 'cost', 'priceeach', 'priceperunit'],
  dnp: ['dnp', 'donotplace', 'donotpopulate', 'populate', 'fitted', 'mount', 'place'],
};

const SUPPLIER_FROM_COLUMN = [
  [/lcsc|jlc/, 'LCSC'],
  [/digikey/, 'Digi-Key'],
  [/mouser/, 'Mouser'],
];

export function normaliseHeader(h) {
  return String(h || '').toLowerCase().replace(/[^a-z0-9]/g, '');
}

function fieldForHeader(header) {
  const n = normaliseHeader(header);
  if (!n) return null;
  for (const [field, aliases] of Object.entries(HEADER_ALIASES)) {
    if (aliases.includes(n)) return field;
  }
  // Looser matches for verbose headers such as "Lead Time (weeks)".
  if (n.startsWith('leadtime')) return 'leadTime';
  if (n.startsWith('manufacturerpart') || n.startsWith('mfrpart')) return 'mpn';
  if (n.startsWith('qty') || n.startsWith('quantity')) return 'qty';
  if (n.startsWith('stock')) return 'stock';
  if (n.startsWith('unitprice')) return 'unitPrice';
  return null;
}

/**
 * Find the header row: the first row (within the first 10) where at least two
 * cells map to known BOM fields. Returns { index, map } or null.
 */
export function findHeader(rows) {
  const limit = Math.min(rows.length, 10);
  for (let i = 0; i < limit; i += 1) {
    const map = {};
    rows[i].forEach((cell, col) => {
      const field = fieldForHeader(cell);
      if (field && map[field] === undefined) map[field] = { col, header: cell };
    });
    if (Object.keys(map).length >= 2) return { index: i, map };
  }
  return null;
}

/**
 * First number in a cell: "1,200" -> 1200, "$0.08" -> 0.08, "12 wks" -> 12.
 * decimalComma (`;`-delimited files) reads "2,5" as 2.5 and "1.200" as 1200. Elsewhere a lone "2,5" is
 * still read as 2.5, while "1,200" (comma before exactly three digits) stays a thousands separator.
 */
export function parseNumber(raw, { decimalComma = false } = {}) {
  if (raw === undefined || raw === null) return null;
  const m = String(raw).match(/(-?)(\d[\d.,]*)/);
  if (!m) return null;
  let digits = m[2].replace(/[.,]+$/, '');
  const commaIsDecimal = digits.includes(',') && (decimalComma || (/^\d+,\d+$/.test(digits) && !/^\d{1,3},\d{3}$/.test(digits)));
  if (commaIsDecimal) digits = digits.replace(/\./g, '').replace(',', '.');
  else if (decimalComma && /^\d{1,3}(\.\d{3})+$/.test(digits)) digits = digits.replace(/\./g, '');
  else digits = digits.replace(/,/g, '');
  const n = digits.match(/^\d+(\.\d+)?/);
  return n ? Number(m[1] + n[0]) : null;
}

/** Lead time in weeks from "12", "12 wks", "84 days", "3 months". */
export function parseLeadTimeWeeks(raw, headerHint = '', numberOpts = {}) {
  if (raw === undefined || raw === null || String(raw).trim() === '') return null;
  const s = String(raw).toLowerCase();
  const n = parseNumber(s, numberOpts);
  if (n === null) return null;
  if (/day|\bd\b/.test(s) || (/day/.test(headerHint.toLowerCase()) && !/w/.test(s))) return round1(n / 7);
  if (/month|mo\b/.test(s)) return round1(n * 4.33);
  return n;
}

function round1(n) {
  return Math.round(n * 10) / 10;
}

export function splitList(raw, { slash = true } = {}) {
  const re = slash ? /[;|/\n]+|,(?![^(]*\))/ : /[;|\n]+|,(?![^(]*\))/;
  return String(raw || '')
    .split(re)
    .map((s) => s.trim())
    .filter(Boolean);
}

/** Expand "R1-R4, R7" into an array of designators. */
export function expandRefs(raw) {
  const out = [];
  for (const token of String(raw || '').split(/[\s,;]+/).filter(Boolean)) {
    const range = token.match(/^([A-Za-z]+)(\d+)-(?:[A-Za-z]+)?(\d+)$/);
    if (range) {
      const [, prefix, a, b] = range;
      const start = Number(a);
      const end = Number(b);
      if (end >= start && end - start < 500) {
        for (let k = start; k <= end; k += 1) out.push(`${prefix}${k}`);
        continue;
      }
    }
    out.push(token);
  }
  return out;
}

const LIFECYCLE_PATTERNS = [
  ['obsolete', /obsolete|discontinued|inactive/],
  ['eol', /eol|end of life|last time buy|ltb/],
  ['nrnd', /nrnd|not recommended/],
  ['preview', /preview|pre-?release|sampling/],
  ['active', /active|production|in production|ok/],
];

export function normaliseLifecycle(raw) {
  const s = String(raw || '').toLowerCase().trim();
  if (!s) return 'unknown';
  for (const [status, re] of LIFECYCLE_PATTERNS) {
    if (re.test(s)) return status;
  }
  return 'unknown';
}

function isDnp(raw, header) {
  const s = String(raw || '').toLowerCase().trim();
  if (!s) return false;
  const h = normaliseHeader(header);
  // Columns such as "Populate"/"Fitted" mean the opposite of "DNP".
  if (['populate', 'fitted', 'mount', 'place'].includes(h)) return /^(no|n|false|0|dnp|dnf)$/.test(s);
  return /^(yes|y|true|1|x|dnp|dnf)$/.test(s);
}

function detectCurrency(raw) {
  const s = String(raw || '');
  const sym = s.match(/[$€£¥₹]/);
  if (sym) return sym[0];
  const code = s.match(/\b(USD|EUR|GBP|KES|CNY|RMB|INR|ZAR)\b/i);
  return code ? code[1].toUpperCase() : null;
}

/**
 * Convert table rows (first rows may be a preamble) into BOM lines.
 * @param {object} [opts] { decimalComma: true when the file used `;` as delimiter (European number format) }
 * @returns {{lines: object[], warnings: string[], columns: string[]}}
 */
export function rowsToBom(rows, { decimalComma = false } = {}) {
  const num = { decimalComma };
  const warnings = [];
  const header = findHeader(rows);
  if (!header) {
    return {
      lines: [],
      warnings: ['No BOM header row found. Expected columns such as MPN, Qty, Supplier, Lead time.'],
      columns: [],
    };
  }
  const { map } = header;
  const get = (row, field) => (map[field] ? row[map[field].col] : undefined);
  const columns = Object.keys(map);

  // Supplier implied by a distributor-specific part-number column (e.g. "LCSC Part #").
  let impliedSupplier = null;
  if (map.supplierPn) {
    const n = normaliseHeader(map.supplierPn.header);
    const hit = SUPPLIER_FROM_COLUMN.find(([re]) => re.test(n));
    if (hit) impliedSupplier = hit[1];
  }

  let currency = null;
  const lines = [];
  rows.slice(header.index + 1).forEach((row, i) => {
    if (row.every((c) => !c)) return;
    const refs = expandRefs(get(row, 'refs'));
    const mpn = (get(row, 'mpn') || '').trim();
    const value = (get(row, 'value') || '').trim();
    const supplierPn = (get(row, 'supplierPn') || '').trim();
    if (!mpn && !value && !supplierPn && refs.length === 0) return;

    let qty = parseNumber(get(row, 'qty'), num);
    if (qty === null && refs.length > 0) qty = refs.length;
    if (qty === null) {
      qty = 1;
      warnings.push(`Line ${i + 1}: no quantity given, assumed 1.`);
    }

    const suppliers = splitList(get(row, 'suppliers'));
    if (suppliers.length === 0 && impliedSupplier && supplierPn) suppliers.push(impliedSupplier);

    const priceRaw = get(row, 'unitPrice');
    if (!currency) currency = detectCurrency(priceRaw);

    lines.push({
      line: i + 1,
      refs,
      mpn,
      manufacturer: (get(row, 'manufacturer') || '').trim(),
      value,
      footprint: (get(row, 'footprint') || '').trim(),
      qtyPerUnit: qty,
      suppliers: [...new Set(suppliers)],
      supplierPn,
      altMpns: splitList(get(row, 'altMpn'), { slash: false }),
      leadTimeWeeks: parseLeadTimeWeeks(get(row, 'leadTime'), map.leadTime ? map.leadTime.header : '', num),
      stock: parseNumber(get(row, 'stock'), num),
      lifecycle: normaliseLifecycle(get(row, 'lifecycle')),
      unitPrice: parseNumber(priceRaw, num),
      dnp: map.dnp ? isDnp(get(row, 'dnp'), map.dnp.header) : false,
    });
  });

  const seen = new Map();
  for (const l of lines) {
    if (!l.mpn) continue;
    const k = l.mpn.toUpperCase();
    if (seen.has(k)) warnings.push(`MPN ${l.mpn} appears on lines ${seen.get(k)} and ${l.line}; check for duplicates.`);
    else seen.set(k, l.line);
  }

  if (lines.length === 0) warnings.push('The BOM header was found but no part rows follow it.');
  return { lines, warnings, columns, currency };
}

export function parseBomText(text) {
  const delimiter = detectDelimiter(text);
  // `;`-delimited exports come from locales that write 2,5 for two and a half.
  return rowsToBom(parseCsv(text, delimiter), { decimalComma: delimiter === ';' });
}

/** Short human label for a line: MPN, else supplier part number, else value. */
export function lineLabel(line) {
  return line.mpn || line.supplierPn || line.value || `Line ${line.line}`;
}

/**
 * Pull BOM rows out of a Jira description in Atlassian Document Format:
 * the first table, or the first code block that parses as a BOM.
 * Returns rows (array of arrays) or null.
 */
export function rowsFromAdf(doc) {
  if (!doc || typeof doc !== 'object') return null;
  const tables = [];
  const codeBlocks = [];
  walk(doc, (node) => {
    if (node.type === 'table') tables.push(node);
    if (node.type === 'codeBlock') codeBlocks.push(textOf(node));
  });
  for (const table of tables) {
    const rows = (table.content || [])
      .filter((r) => r.type === 'tableRow')
      .map((r) => (r.content || []).map((cell) => textOf(cell).trim()));
    if (findHeader(rows)) return rows;
  }
  for (const code of codeBlocks) {
    const rows = parseCsv(code);
    if (findHeader(rows)) return rows;
  }
  return null;
}

function walk(node, visit) {
  if (!node || typeof node !== 'object') return;
  visit(node);
  for (const child of node.content || []) walk(child, visit);
}

function textOf(node) {
  if (!node) return '';
  if (node.type === 'text') return node.text || '';
  if (node.type === 'hardBreak') return '\n';
  const parts = (node.content || []).map(textOf);
  // Separate paragraphs inside a cell with a space, code-block lines are already newline-joined.
  return node.type === 'tableCell' || node.type === 'tableHeader' ? parts.join(' ') : parts.join('');
}
