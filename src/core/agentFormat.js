/**
 * Compact, agent-friendly views of BuildReady results. Rovo turns whatever
 * an action returns into a natural-language reply, so we return small,
 * explicit JSON with the facts and suggested next steps.
 */

import { formatMoney } from './format.js';

export function analysisForAgent(result) {
  const a = result.analysis;
  const s = a.summary;
  return {
    issueKey: result.issueKey,
    bomSource: result.source.name,
    verdict: s.verdict,
    readinessScore: s.score,
    buildQuantity: a.buildQuantity,
    buildDate: a.buildDate || 'not set (add a due date to the issue)',
    partsChecked: s.activeLines,
    dnpLinesSkipped: s.dnpLines,
    riskCounts: s.counts,
    longestLeadTimeWeeks: s.longestLeadWeeks,
    firstOrderByDate: s.firstOrderBy,
    estimatedPartsCost: s.estimatedCost === null ? null : `${formatMoney(s.estimatedCost, result.currency)} for ${s.pricedLines} priced lines`,
    topRisks: a.topRisks.slice(0, 8).map((r) => ({ part: r.part, level: r.level, orderBy: r.orderBy, why: r.messages.join(' ') })),
    recommendedNextSteps: a.recommendations,
    parserWarnings: result.warnings.slice(0, 5),
  };
}

export function subtasksForAgent(res) {
  return {
    issueKey: res.issueKey,
    scope: res.scope === 'all' ? 'every non-DNP part' : 'parts with critical, high or medium risk',
    createdCount: res.created.length,
    created: res.created.map((c) => `${c.key} ${c.part} (${c.level})`),
    alreadyTracked: res.skippedExisting,
    notCreatedOverLimit: res.skippedOverLimit,
    failed: res.failed,
  };
}

export function projectForAgent(res) {
  return {
    projectKey: res.projectKey,
    jqlUsed: res.jql,
    overallVerdict: res.verdict,
    issuesChecked: res.issuesChecked,
    verdictCounts: res.counts,
    averageReadinessScore: res.averageScore,
    criticalParts: res.criticalParts,
    highRiskParts: res.highParts,
    earliestOrderByDate: res.earliestOrderBy,
    issues: res.issues.map((i) => ({
      issueKey: i.issueKey,
      title: i.title,
      verdict: i.verdict,
      score: i.score,
      buildDate: i.buildDate,
      firstOrderBy: i.firstOrderBy,
      topRisk: i.topRisk || i.error || null,
    })),
  };
}
