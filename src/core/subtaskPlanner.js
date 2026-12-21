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

// Priority names to try for each risk level, first match wins. Sites differ: some have
// Critical above Highest, team-managed projects may have no priority field at all.
const PRIORITY_NAMES = {
  critical: ['critical', 'highest', 'blocker'],
  high: ['high', 'major'],
  medium: ['medium'],
  low: ['low', 'minor'],
  ok: ['low', 'lowest', 'minor'],
};

/**
 * What the sub-task create screen lets BuildReady set, from Jira's createmeta field list.
 * Fields missing from the screen are left out, so Jira never rejects a sub-task for them.
 */
export function subtaskFieldOptions(createFields) {
  const list = Array.isArray(createFields) ? createFields : [];
  const field = (id) => list.find((f) => f && f.fieldId === id);
  const allowed = (field('priority') && field('priority').allowedValues) || [];
  const priorityByLevel = {};
  for (const [level, names] of Object.entries(PRIORITY_NAMES)) {
    for (const name of names) {
      const hit = allowed.find((v) => String((v && v.name) || '').toLowerCase() === name);
      if (hit) {
        priorityByLevel[level] = { id: String(hit.id) };
        break;
      }
    }
  }
  return { dueDate: Boolean(field('duedate')), labels: Boolean(field('labels')), priorityByLevel };
}

/**
 * The key that identifies a part among existing sub-task summaries: the full label between "[BOM] " and the
 * final " x<qty>" (so "Cap 10uF x5R x11" keys as "CAP 10UF X5R"). A summary cut short inside the label keys on
 * what is left, which is the same on every run.
 */
export function partKeyFromSummary(summary) {
  const s = String(summary || '').replace(/\s+/g, ' ').trim();
  if (!s.startsWith(`${SUBTASK_PREFIX} `)) return null;
  const m = s.match(/^\[BOM\] (.+) x\d+(?: \(.*)?$/);
  return (m ? m[1] : s.slice(SUBTASK_PREFIX.length + 1)).trim().toUpperCase() || null;
}

/**
 * @param {object} analysis output of analyzeBom
 * @param {object} opts { scope: 'risky'|'all', existingSummaries: string[], parentKey, projectKey, subtaskTypeId,
 *   fieldOptions?: { dueDate: boolean, labels: boolean, priorityByLevel: object } from subtaskFieldOptions }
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

  const fieldOptions = opts.fieldOptions || { dueDate: false, labels: false, priorityByLevel: {} };
  const toCreate = [];
  const skippedExisting = [];
  const skippedOverLimit = [];
  for (const line of candidates) {
    const key = partKeyFromSummary(subtaskSummary(line));
    if (existing.has(key)) {
      skippedExisting.push(lineLabel(line));
      continue;
    }
    if (toCreate.length >= MAX_SUBTASKS_PER_RUN) {
      skippedOverLimit.push(lineLabel(line));
      continue;
    }
    existing.add(key);
    const fields = {
      project: { key: opts.projectKey },
      parent: { key: opts.parentKey },
      issuetype: { id: String(opts.subtaskTypeId) },
      summary: subtaskSummary(line),
      description: partSubtaskDescriptionAdf(line, analysis),
    };
    if (fieldOptions.labels) fields.labels = ['buildready', `bom-risk-${line.level}`];
    // The order-by date is when the part must be ordered, so it is the sub-task's due date.
    if (fieldOptions.dueDate && /^\d{4}-\d{2}-\d{2}$/.test(String(line.orderBy || ''))) fields.duedate = line.orderBy;
    if (fieldOptions.priorityByLevel && fieldOptions.priorityByLevel[line.level]) fields.priority = fieldOptions.priorityByLevel[line.level];
    toCreate.push({ part: lineLabel(line), level: line.level, fields });
  }
  return { scope, toCreate, skippedExisting, skippedOverLimit };
}
