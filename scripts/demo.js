/**
 * Offline demo: run BuildReady's analysis on a BOM file without Jira.
 *   node scripts/demo.js samples/esp32-sensor-node-bom.csv [buildQuantity] [buildDate YYYY-MM-DD]
 */
import { readFileSync } from 'node:fs';
import { parseBomText, lineLabel } from '../src/core/bomParser.js';
import { analyzeBom } from '../src/core/riskEngine.js';
import { formatMoney } from '../src/core/format.js';

const [file, qty = '25', date = '2027-02-15'] = process.argv.slice(2);
if (!file) {
  console.error('Usage: node scripts/demo.js <bom.csv> [buildQuantity] [buildDate]');
  process.exit(1);
}
const parsed = parseBomText(readFileSync(file, 'utf8'));
const a = analyzeBom(parsed.lines, { buildQuantity: Number(qty), buildDate: date, today: new Date() });
const s = a.summary;
console.log(`\nBuildReady check for ${file}`);
console.log(`Verdict ${s.verdict}, readiness ${s.score}/100, ${a.buildQuantity} units, build date ${a.buildDate}`);
console.log(`Risks: ${JSON.stringify(s.counts)}; DNP skipped: ${s.dnpLines}; est. cost ${formatMoney(s.estimatedCost, parsed.currency)}\n`);
for (const l of a.lines) {
  const flag = l.level.toUpperCase().padEnd(8);
  console.log(`${flag} ${lineLabel(l).padEnd(26)} need ${String(l.needQty).padStart(4)}  ${l.orderBy ? `order by ${l.orderBy}` : ''}`);
  for (const r of l.risks) console.log(`           - ${r.message}`);
}
console.log('\nNext steps:');
a.recommendations.forEach((r, i) => console.log(`${i + 1}. ${r}`));
if (parsed.warnings.length) console.log('\nWarnings:', parsed.warnings.join(' '));
