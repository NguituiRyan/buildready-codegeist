/**
 * Storage layout on Forge KVS (app storage, never leaves Atlassian):
 *   settings:<PROJECT>            project settings (thresholds, default build qty)
 *   opts:<ISSUE>                  per-issue overrides { buildQuantity, buildDate }
 *   paste:<ISSUE>                 BOM text pasted in the panel { text, savedAt }
 *   result:<ISSUE>                last full analysis (for the panel)
 *   summary:<PROJECT>:<ISSUE>     compact record for the project dashboard / rollups
 *
 * `kvs` is injected: the real @forge/kvs client in production, a Map-backed
 * fake in tests (see test/helpers.js).
 */
import { DEFAULT_SETTINGS } from '../core/riskEngine.js';

const MAX_RESULT_LINES = 200; // keeps one stored value well under the KVS value-size limit

export function createStore({ kvs, beginsWith }) {
  async function listProjectSummaries(projectKey, limit = 100) {
    const out = [];
    let cursor;
    do {
      let q = kvs.query().where('key', beginsWith(`summary:${projectKey}:`)).limit(Math.min(limit - out.length, 100));
      if (cursor) q = q.cursor(cursor);
      const page = await q.getMany();
      out.push(...page.results.map((r) => r.value));
      cursor = page.nextCursor;
    } while (cursor && out.length < limit);
    return out;
  }

  return {
    async getSettings(projectKey) {
      const saved = (await kvs.get(`settings:${projectKey}`)) || {};
      return { ...DEFAULT_SETTINGS, ...saved };
    },

    async saveSettings(projectKey, input) {
      const clean = sanitiseSettings(input);
      await kvs.set(`settings:${projectKey}`, clean);
      return { ...DEFAULT_SETTINGS, ...clean };
    },

    async getIssueOptions(issueKey) {
      return (await kvs.get(`opts:${issueKey}`)) || {};
    },

    async saveIssueOptions(issueKey, opts) {
      const clean = { ...((await kvs.get(`opts:${issueKey}`)) || {}) };
      const qty = Number(opts.buildQuantity);
      if (Number.isFinite(qty) && qty >= 1 && qty <= 1000000) clean.buildQuantity = Math.round(qty);
      if (opts.buildDate && /^\d{4}-\d{2}-\d{2}$/.test(opts.buildDate)) clean.buildDate = opts.buildDate;
      await kvs.set(`opts:${issueKey}`, clean);
      return clean;
    },

    getPastedBom(issueKey) {
      return kvs.get(`paste:${issueKey}`);
    },

    async savePastedBom(issueKey, text, savedAt) {
      const value = { text: String(text || '').slice(0, 100000), savedAt };
      await kvs.set(`paste:${issueKey}`, value);
      return value;
    },

    clearPastedBom(issueKey) {
      return kvs.delete(`paste:${issueKey}`);
    },

    getResult(issueKey) {
      return kvs.get(`result:${issueKey}`);
    },

    async saveResult(projectKey, issueKey, title, result) {
      const trimmed = { ...result, analysis: { ...result.analysis, lines: result.analysis.lines.slice(0, MAX_RESULT_LINES) } };
      await kvs.set(`result:${issueKey}`, trimmed);
      const s = result.analysis.summary;
      const record = {
        issueKey,
        title,
        verdict: s.verdict,
        score: s.score,
        counts: s.counts,
        activeLines: s.activeLines,
        firstOrderBy: s.firstOrderBy,
        buildDate: result.analysis.buildDate,
        buildQuantity: result.analysis.buildQuantity,
        analysedOn: result.analysis.analysedOn,
        topRisk: result.analysis.topRisks[0] ? `${result.analysis.topRisks[0].part}: ${result.analysis.topRisks[0].messages[0]}` : null,
      };
      await kvs.set(`summary:${projectKey}:${issueKey}`, record);
      return record;
    },

    listProjectSummaries,

    /** Delete the project's dashboard records except those for keepIssueKeys (the issues the last scan checked). */
    async pruneProjectSummaries(projectKey, keepIssueKeys) {
      const keep = new Set(keepIssueKeys);
      const records = await listProjectSummaries(projectKey, 1000);
      const stale = records.filter((r) => r && !keep.has(r.issueKey));
      await Promise.all(stale.map((r) => kvs.delete(`summary:${projectKey}:${r.issueKey}`)));
      return stale.map((r) => r.issueKey);
    },
  };
}

export function sanitiseSettings(input = {}) {
  const out = {};
  const num = (v, min, max) => {
    const n = Number(v);
    return Number.isFinite(n) && n >= min && n <= max ? n : undefined;
  };
  const lt = num(input.leadTimeThresholdWeeks, 1, 104);
  if (lt !== undefined) out.leadTimeThresholdWeeks = lt;
  const buf = num(input.orderBufferDays, 0, 90);
  if (buf !== undefined) out.orderBufferDays = Math.round(buf);
  const att = num(input.attritionPercent, 0, 100);
  if (att !== undefined) out.attritionPercent = att;
  const qty = num(input.defaultBuildQuantity, 1, 1000000);
  if (qty !== undefined) out.defaultBuildQuantity = Math.round(qty);
  return out;
}
