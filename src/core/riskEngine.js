/**
 * Build-readiness rules for a hardware BOM.
 *
 * Every rule is deterministic and explainable: each risk carries a code,
 * a severity and a plain-English message so that the Jira panel, the Jira
 * comment and the Rovo agent all say exactly the same thing.
 */
import { lineLabel } from './bomParser.js';

export const SEVERITY_ORDER = ['critical', 'high', 'medium', 'low'];

/** How much of a line's readiness survives its worst risk. */
const LINE_SCORE = { critical: 0, high: 0.4, medium: 0.8, low: 0.95, ok: 1 };

export const DEFAULT_SETTINGS = Object.freeze({
  leadTimeThresholdWeeks: 8,
  orderBufferDays: 7,
  attritionPercent: 5,
  defaultBuildQuantity: 10,
});

const DAY_MS = 24 * 60 * 60 * 1000;

export function toIsoDate(d) {
  return new Date(d).toISOString().slice(0, 10);
}

/** Parse YYYY-MM-DD as a UTC date, or return null. */
export function parseIsoDate(s) {
  if (!s) return null;
  const m = String(s).match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!m) return null;
  const t = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  return Number.isNaN(t) ? null : new Date(t);
}

function startOfDayUtc(d) {
  const x = new Date(d);
  return new Date(Date.UTC(x.getUTCFullYear(), x.getUTCMonth(), x.getUTCDate()));
}

export function worstSeverity(risks) {
  for (const s of SEVERITY_ORDER) {
    if (risks.some((r) => r.severity === s)) return s;
  }
  return 'ok';
}

/**
 * Assess one BOM line.
 * @param {object} line normalised line from bomParser
 * @param {object} ctx { buildQuantity, buildDate (Date|null), today (Date), settings }
 */
export function assessLine(line, ctx) {
  const { buildQuantity, buildDate, today, settings } = ctx;
  const risks = [];
  const add = (code, severity, message) => risks.push({ code, severity, message });

  // Round away float noise first: 1 x 100 x 1.1 is 110.00000000000001, which must not become 111.
  const needQty = Math.ceil(Number((line.qtyPerUnit * buildQuantity * (1 + settings.attritionPercent / 100)).toFixed(6)));

  if (line.dnp) {
    return { ...line, needQty: 0, risks: [], level: 'dnp', orderBy: null };
  }

  if (!line.mpn && !line.supplierPn) {
    add('MISSING_MPN', 'medium', 'No manufacturer part number, so the part cannot be ordered unambiguously.');
  }

  if (line.suppliers.length === 0 && !ctx.noSourcingData) {
    add('NO_SOURCE', 'high', 'No supplier listed for this part.');
  } else if (line.suppliers.length === 1 && line.altMpns.length === 0) {
    add('SINGLE_SOURCE', 'medium', `Single source (${line.suppliers[0]}) and no approved alternate part.`);
  }

  switch (line.lifecycle) {
    case 'obsolete':
      add('LIFECYCLE_OBSOLETE', 'critical', 'Part is obsolete. Choose a replacement before the build.');
      break;
    case 'eol':
      add('LIFECYCLE_EOL', 'high', 'Part is end-of-life / last-time-buy. Buy now or qualify an alternate.');
      break;
    case 'nrnd':
      add('LIFECYCLE_NRND', 'medium', 'Part is not recommended for new designs.');
      break;
    case 'preview':
      add('LIFECYCLE_PREVIEW', 'medium', 'Part is pre-production; availability may be limited.');
      break;
    default:
      break;
  }

  if (line.stock !== null && line.stock !== undefined) {
    if (line.stock < needQty) {
      add('STOCK_SHORT', 'high', `Only ${line.stock} in stock; this build needs ${needQty}.`);
    } else if (line.stock < needQty * 2) {
      add('STOCK_THIN', 'low', `Stock (${line.stock}) covers this build (${needQty}) with little margin.`);
    }
  }

  let orderBy = null;
  const lead = line.leadTimeWeeks;
  // Lead time only matters when the part cannot simply be bought from stock.
  const stockCovers = line.stock !== null && line.stock !== undefined && line.stock >= needQty;
  if (lead !== null && lead !== undefined && !stockCovers) {
    if (lead >= settings.leadTimeThresholdWeeks) {
      add('LONG_LEAD', 'high', `Lead time ${lead} weeks (threshold ${settings.leadTimeThresholdWeeks}).`);
    }
    if (buildDate) {
      const orderByDate = new Date(buildDate.getTime() - (lead * 7 + settings.orderBufferDays) * DAY_MS);
      orderBy = toIsoDate(orderByDate);
      const daysLeft = Math.round((orderByDate.getTime() - startOfDayUtc(today).getTime()) / DAY_MS);
      if (daysLeft < 0) {
        add('MISSES_BUILD_DATE', 'critical', `Should have been ordered by ${orderBy}; it will arrive after the build date.`);
      } else if (daysLeft <= 7) {
        add('ORDER_NOW', 'high', `Order by ${orderBy} (${daysLeft} day${daysLeft === 1 ? '' : 's'} left) to make the build date.`);
      }
    }
  } else if (!ctx.noSourcingData && (lead === null || lead === undefined) && (line.stock === null || line.stock === undefined)) {
    add('UNKNOWN_AVAILABILITY', 'low', 'No lead time or stock figure; availability is unknown.');
  }

  const level = worstSeverity(risks);
  return { ...line, needQty, risks, level, orderBy };
}

/**
 * Analyse a whole BOM.
 * @param {object[]} lines output of parseBomText().lines
 * @param {object} opts { buildQuantity, buildDate: 'YYYY-MM-DD'|null, today: Date, settings }
 */
export function analyzeBom(lines, opts = {}) {
  const settings = { ...DEFAULT_SETTINGS, ...(opts.settings || {}) };
  const buildQuantity = Math.max(1, Math.round(Number(opts.buildQuantity) || settings.defaultBuildQuantity));
  const today = opts.today ? new Date(opts.today) : new Date();
  const buildDate = parseIsoDate(opts.buildDate);
  const sourcingFields = ['suppliers', 'leadTime', 'stock', 'lifecycle'];
  const noSourcingData = opts.columns ? !sourcingFields.some((field) => opts.columns.includes(field)) : !lines.some((l) => l.suppliers.length || l.leadTimeWeeks != null || l.stock != null || (l.lifecycle && l.lifecycle !== 'unknown'));
  const warnings = noSourcingData && lines.length ? ['No sourcing data in this BOM: add supplier, lead time and stock columns to score readiness'] : [];
  const ctx = { buildQuantity, buildDate, today, settings, noSourcingData };

  const assessed = lines.map((l) => assessLine(l, ctx));
  const active = assessed.filter((l) => l.level !== 'dnp');
  const counts = { critical: 0, high: 0, medium: 0, low: 0, ok: 0 };
  for (const l of active) counts[l.level] += 1;

  // Without any sourcing columns there is nothing to score: the BOM is NO_DATA, not READY.
  const scored = active.length > 0 && !noSourcingData;
  const score = scored
    ? Math.round((100 * active.reduce((sum, l) => sum + LINE_SCORE[l.level], 0)) / active.length)
    : 0;

  let verdict;
  if (!scored) verdict = 'NO_DATA';
  else if (counts.critical > 0) verdict = 'BLOCKED';
  // 80 is the score of a BOM where every line has a medium risk; that is not ready.
  else if (counts.high > 0 || score <= 80) verdict = 'AT_RISK';
  else verdict = 'READY';

  const leads = active.map((l) => l.leadTimeWeeks).filter((n) => typeof n === 'number');
  const longestLeadWeeks = leads.length ? Math.max(...leads) : null;

  const withOrderBy = active.filter((l) => l.orderBy).sort((a, b) => a.orderBy.localeCompare(b.orderBy));
  const firstOrderBy = withOrderBy.length ? withOrderBy[0].orderBy : null;

  const priced = active.filter((l) => typeof l.unitPrice === 'number');
  const estimatedCost = priced.length
    ? Math.round(priced.reduce((s, l) => s + l.unitPrice * l.needQty, 0) * 100) / 100
    : null;

  const ranked = [...active]
    .filter((l) => l.risks.length > 0)
    .sort((a, b) => rank(a.level) - rank(b.level) || (b.leadTimeWeeks || 0) - (a.leadTimeWeeks || 0));

  return {
    buildQuantity,
    buildDate: buildDate ? toIsoDate(buildDate) : null,
    analysedOn: toIsoDate(today),
    settings,
    warnings,
    lines: assessed,
    summary: {
      totalLines: assessed.length,
      activeLines: active.length,
      dnpLines: assessed.length - active.length,
      counts,
      score,
      verdict,
      longestLeadWeeks,
      firstOrderBy,
      estimatedCost,
      pricedLines: priced.length,
    },
    topRisks: ranked.slice(0, 10).map((l) => ({
      line: l.line,
      part: lineLabel(l),
      level: l.level,
      refs: l.refs.slice(0, 8),
      orderBy: l.orderBy,
      messages: l.risks.map((r) => r.message),
    })),
    recommendations: recommend(assessed, { counts, verdict, buildDate, firstOrderBy }),
  };
}

function rank(level) {
  const i = SEVERITY_ORDER.indexOf(level);
  return i === -1 ? SEVERITY_ORDER.length : i;
}

function recommend(lines, { counts, verdict, buildDate, firstOrderBy }) {
  const out = [];
  const has = (code) => lines.filter((l) => l.risks.some((r) => r.code === code));
  const names = (ls) => ls.slice(0, 5).map(lineLabel).join(', ') + (ls.length > 5 ? ` and ${ls.length - 5} more` : '');

  const obsolete = has('LIFECYCLE_OBSOLETE');
  if (obsolete.length) out.push(`Replace obsolete parts before the build: ${names(obsolete)}.`);
  const late = has('MISSES_BUILD_DATE');
  if (late.length) out.push(`Move the build date or find stock for parts that can no longer arrive in time: ${names(late)}.`);
  const now = has('ORDER_NOW');
  if (now.length) out.push(`Place orders this week for: ${names(now)}.`);
  const shortStock = has('STOCK_SHORT');
  if (shortStock.length) out.push(`Secure stock or split the order across suppliers for: ${names(shortStock)}.`);
  const longLead = has('LONG_LEAD');
  if (longLead.length && !late.length) out.push(`Order long-lead parts first: ${names(longLead)}.`);
  const noSource = has('NO_SOURCE');
  if (noSource.length) out.push(`Add a supplier for: ${names(noSource)}.`);
  const single = has('SINGLE_SOURCE');
  if (single.length) out.push(`Qualify a second source for ${single.length} single-source part${single.length === 1 ? '' : 's'}.`);
  const eol = [...has('LIFECYCLE_EOL'), ...has('LIFECYCLE_NRND')];
  if (eol.length) out.push(`Plan last-time buys or alternates for ageing parts: ${names(eol)}.`);
  if (!buildDate) out.push('Set a due date on this issue so BuildReady can work out order-by dates.');
  if (firstOrderBy && !late.length) out.push(`The first order-by date is ${firstOrderBy}.`);
  if (verdict === 'READY' && counts.ok > 0 && !lines.every((l) => !l.suppliers.length && l.leadTimeWeeks == null && l.stock == null && (!l.lifecycle || l.lifecycle === 'unknown'))) out.push('No blocking risks found. Kit the parts and schedule the build.');
  return out;
}
