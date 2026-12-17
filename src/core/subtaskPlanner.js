/**
 * Plans the Jira sub-tasks for BOM lines. Pure: it returns the field payloads
 * and never calls Jira, which keeps it testable and idempotent.
 */
import { lineLabel } from './bomParser.js';
import { partSubtaskDescriptionAdf } from './adf.js';

export const SUBTASK_PREFIX = '[BOM]';
export const MAX_SUBTASKS_PER_RUN = 50; // Jira's bulk-create limit.

export function subtaskSummary(line) {
  const label = lineLabel(line).replace(/\s+/g, ' ').trim();
  const base = `${SUBTASK_PREFIX} ${label} x${line.needQty}`;
  const suffix = line.level && !['ok', 'dnp'].includes(line.level) ? ` (${line.level} risk)` : '';
  return (base + suffix).slice(0, 254);
}

/** The key that identifies a part among existing sub-task summaries. */
export function partKeyFromSummary(summary) {
  const m = String(summary || '').match(/^\[BOM\]\s+(.+?)\s+x\d+/);
  return m ? m[1].trim().toUpperCase() : null;
}

/**
 * @param {object} analysis output of analyzeBom
 * @param {object} opts { scope: 'risky'|'all', existingSummaries: string[], parentKey, projectKey, subtaskTypeId }
 * @returns {{ toCreate: object[], skippedExisting: string[], skippedOverLimit: string[] }}
 */
export function planSubtasks(analysis, opts) {
  const scope = opts.scope === 'all' ? 'all' : 'risky';
  const existing = new Set((opts.existingSummaries || []).map(partKeyFromSummary).filter(Boolean));
  const candidates = analysis.lines.filter((l) => {
    if (l.level === 'dnp') return false;
    if (scope === 'all') return true;
    return ['critical', 'high', 'medium'].includes(l.level);
  });

  const toCreate = [];
  const skippedExisting = [];
  const skippedOverLimit = [];
  for (const line of candidates) {
    const key = lineLabel(line).replace(/\s+/g, ' ').trim().toUpperCase();
    if (existing.has(key)) {
      skippedExisting.push(lineLabel(line));
      continue;
    }
    if (toCreate.length >= MAX_SUBTASKS_PER_RUN) {
      skippedOverLimit.push(lineLabel(line));
      continue;
    }
    existing.add(key);
    toCreate.push({
      part: lineLabel(line),
      level: line.level,
      fields: {
        project: { key: opts.projectKey },
        parent: { key: opts.parentKey },
        issuetype: { id: String(opts.subtaskTypeId) },
        summary: subtaskSummary(line),
        description: partSubtaskDescriptionAdf(line, analysis),
        labels: ['buildready', `bom-risk-${line.level}`],
      },
    });
  }
  return { scope, toCreate, skippedExisting, skippedOverLimit };
}
