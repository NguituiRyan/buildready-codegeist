/**
 * BuildReady use cases. Shared by the UI Kit resolvers and the Rovo actions,
 * so the Jira panel and the agent always give the same answer.
 *
 * Dependencies are injected: { jira, store, now }.
 */
import { parseBomText, rowsToBom, rowsFromAdf } from '../core/bomParser.js';
import { analyzeBom } from '../core/riskEngine.js';
import { readinessCommentAdf } from '../core/adf.js';
import { planSubtasks, subtaskFieldOptions } from '../core/subtaskPlanner.js';
import { rollupProject } from '../core/rollup.js';
import { pickBomAttachment } from './jiraClient.js';
import esp32 from '../core/samples/esp32-sensor-node-bom.js';
import lora from '../core/samples/lora-gateway-bom.js';
const SAMPLES = { esp32: { text: esp32, name: 'ESP32 sensor node' }, lora: { text: lora, name: 'LoRa gateway' } };

export class UserFacingError extends Error {}

const ISSUE_KEY_RE = /^[A-Z][A-Z0-9_]+-\d+$/;
const PROJECT_KEY_RE = /^[A-Z][A-Z0-9_]+$/;

export function normaliseIssueKey(raw) {
  const key = String(raw || '').trim().toUpperCase();
  if (!ISSUE_KEY_RE.test(key)) throw new UserFacingError(`"${raw}" is not a Jira issue key (expected something like HW-42).`);
  return key;
}

export function normaliseProjectKey(raw) {
  const key = String(raw || '').trim().toUpperCase();
  if (!PROJECT_KEY_RE.test(key)) throw new UserFacingError(`"${raw}" is not a Jira project key (expected something like HW).`);
  return key;
}

export function createBuildReadyService({ jira, store, now = () => new Date() }) {
  /** Find the BOM for an issue: newest of pasted text and a CSV attachment, else a table/code block in the description. */
  async function loadBom(issue) {
    const fields = issue.fields || {};
    const pasted = await store.getPastedBom(issue.key);
    const attachment = pickBomAttachment(fields.attachment);

    const pastedIsNewer = pasted && pasted.text && (!attachment || toTime(pasted.savedAt) >= toTime(attachment.created));
    if (pastedIsNewer) {
      return { parsed: parseBomText(pasted.text), source: { type: 'pasted', name: 'BOM pasted in the BuildReady panel' } };
    }
    if (attachment) {
      const text = await jira.getAttachmentText(attachment.id);
      return { parsed: parseBomText(text), source: { type: 'attachment', name: attachment.filename, id: attachment.id } };
    }
    const rows = rowsFromAdf(fields.description);
    if (rows) return { parsed: rowsToBom(rows), source: { type: 'description', name: 'table in the issue description' } };
    return null;
  }

  async function analyzeIssue(rawKey, overrides = {}) {
    const issueKey = normaliseIssueKey(rawKey);
    const issue = await jira.getIssue(issueKey);
    return analyzeLoadedIssue(issue, overrides);
  }

  async function analyzeLoadedIssue(issue, overrides = {}) {
    const issueKey = issue.key;
    const projectKey = issue.fields.project.key;
    let bom;
    if (overrides.sample) {
      const sample = SAMPLES[overrides.sample];
      if (!sample) throw new UserFacingError('Unknown sample BOM.');
      if (pickBomAttachment(issue.fields.attachment)) throw new UserFacingError('Remove the BOM attachment before using sample data.');
      bom = { parsed: parseBomText(sample.text), source: { type: 'sample', name: sample.name, sample: overrides.sample } };
    } else bom = await loadBom(issue);
    if (!bom) {
      throw new UserFacingError(
        `No BOM found on ${issueKey}. Attach a .csv BOM, add a BOM table to the description, or paste one in the BuildReady panel.`,
      );
    }
    if (bom.parsed.lines.length === 0) {
      throw new UserFacingError(`The BOM on ${issueKey} (${bom.source.name}) could not be read: ${bom.parsed.warnings.join(' ')}`);
    }

    const settings = await store.getSettings(projectKey);
    const saved = await store.getIssueOptions(issueKey);
    const buildQuantity = overrides.buildQuantity || saved.buildQuantity || settings.defaultBuildQuantity;
    const buildDate = overrides.buildDate || saved.buildDate || issue.fields.duedate || null;

    const analysis = analyzeBom(bom.parsed.lines, { buildQuantity, buildDate, today: now(), settings, columns: bom.parsed.columns });
    const result = {
      issueKey,
      projectKey,
      title: issue.fields.summary,
      source: bom.source,
      warnings: [...bom.parsed.warnings, ...analysis.warnings].slice(0, 20),
      columns: bom.parsed.columns,
      currency: bom.parsed.currency || null,
      analysis,
    };
    if (!overrides.sample) await store.saveResult(projectKey, issueKey, issue.fields.summary, result);
    return result;
  }

  async function createPartSubtasks(rawKey, { scope = 'risky', sample, buildQuantity, buildDate } = {}) {
    const issueKey = normaliseIssueKey(rawKey);
    const issue = await jira.getIssue(issueKey);
    if (issue.fields.issuetype && issue.fields.issuetype.subtask) {
      throw new UserFacingError(`${issueKey} is itself a sub-task. Run BuildReady on its parent issue.`);
    }
    const result = await analyzeLoadedIssue(issue, { sample, buildQuantity, buildDate });
    const subtaskTypeId = await jira.getSubtaskTypeId(result.projectKey);
    if (!subtaskTypeId) throw new UserFacingError(`Project ${result.projectKey} has no sub-task issue type enabled.`);
    let fieldOptions = { dueDate: false, labels: false, priorityByLevel: {} };
    try {
      fieldOptions = subtaskFieldOptions(await jira.getCreateFields(result.projectKey, subtaskTypeId));
    } catch {
      // Without the create screen, create sub-tasks with the basic fields only.
    }
    const plan = planSubtasks(result.analysis, {
      fieldOptions,
      scope,
      parentKey: issueKey,
      projectKey: result.projectKey,
      subtaskTypeId,
      existingSummaries: (issue.fields.subtasks || []).map((s) => s.fields && s.fields.summary),
    });

    let created = [];
    let failed = [];
    if (plan.toCreate.length) {
      const res = await jira.bulkCreateIssues(plan.toCreate.map((p) => p.fields));
      const keys = (res && res.issues) || [];
      const errors = (res && res.errors) || [];
      const failedIdx = new Set(errors.map((e) => e.failedElementNumber));
      let k = 0;
      plan.toCreate.forEach((p, i) => {
        if (failedIdx.has(i)) {
          const err = errors.find((e) => e.failedElementNumber === i);
          failed.push({ part: p.part, reason: summariseJiraError(err) });
        } else if (keys[k]) {
          created.push({ part: p.part, level: p.level, key: keys[k].key });
          k += 1;
        }
      });
    }
    return {
      issueKey,
      scope: plan.scope,
      created,
      failed,
      skippedExisting: plan.skippedExisting,
      skippedOverLimit: plan.skippedOverLimit,
    };
  }

  async function postReadinessComment(rawKey) {
    const result = await analyzeIssue(rawKey);
    const comment = await jira.addComment(result.issueKey, readinessCommentAdf(result.analysis, { sourceName: result.source.name }));
    return { issueKey: result.issueKey, commentId: comment && comment.id, verdict: result.analysis.summary.verdict, score: result.analysis.summary.score };
  }

  /** prune: drop stored dashboard records for issues this scan did not check (the project page's Re-scan). */
  async function projectReadiness(rawProjectKey, { jql, maxIssues = 10, prune = false } = {}) {
    const projectKey = normaliseProjectKey(rawProjectKey);
    const query = buildProjectJql(projectKey, jql);
    const issues = await jira.searchIssues(query, Math.min(Math.max(1, maxIssues), 20));
    const items = [];
    for (const it of issues) {
      try {
        const r = await analyzeIssue(it.key);
        const s = r.analysis.summary;
        items.push({
          issueKey: it.key,
          summary: it.fields && it.fields.summary,
          record: {
            verdict: s.verdict,
            score: s.score,
            counts: s.counts,
            activeLines: s.activeLines,
            firstOrderBy: s.firstOrderBy,
            buildDate: r.analysis.buildDate,
            analysedOn: r.analysis.analysedOn,
            topRisk: r.analysis.topRisks[0] ? `${r.analysis.topRisks[0].part}: ${r.analysis.topRisks[0].messages[0]}` : null,
          },
        });
      } catch (e) {
        items.push({ issueKey: it.key, summary: it.fields && it.fields.summary, error: e instanceof UserFacingError ? 'No readable BOM' : 'Could not be checked' });
      }
    }
    // Done, deleted or out-of-scope issues stop counting toward the dashboard's overall verdict.
    if (prune) await store.pruneProjectSummaries(projectKey, items.filter((i) => i.record).map((i) => i.issueKey));
    return { projectKey, jql: query, ...rollupProject(items) };
  }

  async function projectDashboard(rawProjectKey) {
    const projectKey = normaliseProjectKey(rawProjectKey);
    const records = await store.listProjectSummaries(projectKey);
    const settings = await store.getSettings(projectKey);
    return { projectKey, settings, ...rollupProject(records.map((r) => ({ issueKey: r.issueKey, summary: r.title, record: r }))) };
  }

  return {
    analyzeIssue,
    createPartSubtasks,
    postReadinessComment,
    projectReadiness,
    projectDashboard,
    getLastResult: (key) => store.getResult(normaliseIssueKey(key)),
    savePastedBom: (key, text) => store.savePastedBom(normaliseIssueKey(key), text, now().toISOString()),
    clearPastedBom: (key) => store.clearPastedBom(normaliseIssueKey(key)),
    hasPastedBom: async (key) => Boolean(await store.getPastedBom(normaliseIssueKey(key))),
    getIssueOptions: (key) => store.getIssueOptions(normaliseIssueKey(key)),
    getIssueDueDate: async (key) => {
      const issue = await jira.getIssue(normaliseIssueKey(key));
      return (issue && issue.fields && issue.fields.duedate) || null;
    },
    saveIssueOptions: (key, opts) => store.saveIssueOptions(normaliseIssueKey(key), opts),
    getSettings: (pk) => store.getSettings(normaliseProjectKey(pk)),
    saveSettings: async (pk, s) => {
      const projectKey = normaliseProjectKey(pk);
      if (!(await jira.canAdministerProject(projectKey))) {
        throw new UserFacingError('Only project administrators can change the BuildReady rules for this project.');
      }
      return store.saveSettings(projectKey, s);
    },
  };
}

const DEFAULT_ISSUE_FILTER = 'attachments is not EMPTY OR labels = bom';

/**
 * Always scope to open, non-sub-task issues in the project (so BuildReady's own [BOM] sub-tasks never fill the
 * issue cap), AND the user's JQL in parentheses, or the default filter. Any ORDER BY moves to the end.
 */
export function buildProjectJql(projectKey, jql) {
  const [where, ...orderParts] = String(jql || '').trim().split(/\border\s+by\b/i);
  const order = orderParts.join('order by').trim();
  const orderBy = order ? ` ORDER BY ${order}` : ' ORDER BY duedate ASC';
  const condition = where.trim() || DEFAULT_ISSUE_FILTER;
  return `project = "${projectKey}" AND issuetype not in subTaskIssueTypes() AND statusCategory != Done AND (${condition})${orderBy}`;
}

/** Jira timestamps look like 2026-12-17T10:00:00.000+0300; make them parseable. */
export function toTime(value) {
  if (!value) return 0;
  const t = Date.parse(String(value).replace(/([+-]\d{2})(\d{2})$/, '$1:$2'));
  return Number.isNaN(t) ? 0 : t;
}

function summariseJiraError(err) {
  if (!err || !err.elementErrors) return 'Jira rejected this sub-task.';
  const e = err.elementErrors;
  const msgs = [...(e.errorMessages || []), ...Object.values(e.errors || {})];
  return msgs.join(' ') || 'Jira rejected this sub-task.';
}
