/**
 * Minimal, dependency-free CSV/TSV parser.
 * Handles quoted fields, escaped quotes (""), CRLF/LF line endings,
 * a UTF-8 byte-order mark, and auto-detects the delimiter (, ; or tab).
 */

const CANDIDATE_DELIMITERS = [',', ';', '\t', '|'];

export function detectDelimiter(text) {
  const sample = String(text || '')
    .split(/\r?\n/)
    .filter((l) => l.trim().length > 0)
    .slice(0, 10);
  let best = ',';
  let bestScore = -1;
  for (const d of CANDIDATE_DELIMITERS) {
    const counts = sample.map((line) => countOutsideQuotes(line, d));
    const nonZero = counts.filter((c) => c > 0);
    if (nonZero.length === 0) continue;
    // Prefer delimiters that appear consistently and often.
    const avg = nonZero.reduce((a, b) => a + b, 0) / nonZero.length;
    const score = nonZero.length * 10 + avg;
    if (score > bestScore) {
      bestScore = score;
      best = d;
    }
  }
  return best;
}

function countOutsideQuotes(line, delimiter) {
  let inQuotes = false;
  let count = 0;
  for (const ch of line) {
    if (ch === '"') inQuotes = !inQuotes;
    else if (ch === delimiter && !inQuotes) count += 1;
  }
  return count;
}

/**
 * Parse delimited text into an array of rows (arrays of trimmed strings).
 * Blank lines are dropped.
 */
export function parseCsv(text, delimiter) {
  let input = String(text || '');
  if (input.charCodeAt(0) === 0xfeff) input = input.slice(1);
  const d = delimiter || detectDelimiter(input);
  const rows = [];
  let row = [];
  let field = '';
  let inQuotes = false;

  for (let i = 0; i < input.length; i += 1) {
    const ch = input[i];
    if (inQuotes) {
      if (ch === '"') {
        if (input[i + 1] === '"') {
          field += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        field += ch;
      }
      continue;
    }
    if (ch === '"') {
      inQuotes = true;
    } else if (ch === d) {
      row.push(field.trim());
      field = '';
    } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && input[i + 1] === '\n') i += 1;
      row.push(field.trim());
      field = '';
      if (row.some((c) => c !== '')) rows.push(row);
      row = [];
    } else {
      field += ch;
    }
  }
  row.push(field.trim());
  if (row.some((c) => c !== '')) rows.push(row);
  return rows;
}
