/**
 * Rolls per-issue analyses up into a project / sprint build-readiness view.
 */
const VERDICT_RANK = { BLOCKED: 0, AT_RISK: 1, NO_DATA: 2, READY: 3 };

/**
 * @param {Array<{issueKey, summary?, record?: object, error?: string}>} items
 *   record is the stored summary record written by the service.
 */
export function rollupProject(items) {
  const issues = items.map((it) =>
    it.record
      ? { issueKey: it.issueKey, title: it.summary || it.record.title || '', ...pick(it.record) }
      : { issueKey: it.issueKey, title: it.summary || '', verdict: 'NO_DATA', score: null, error: it.error || 'No BOM found' },
  );
  issues.sort((a, b) => (VERDICT_RANK[a.verdict] ?? 9) - (VERDICT_RANK[b.verdict] ?? 9) || (a.score ?? 101) - (b.score ?? 101));

  // NO_DATA issues have no real score, so they do not pull the average down.
  const scored = issues.filter((i) => typeof i.score === 'number' && i.verdict !== 'NO_DATA');
  const counts = { BLOCKED: 0, AT_RISK: 0, READY: 0, NO_DATA: 0 };
  for (const i of issues) counts[i.verdict] = (counts[i.verdict] || 0) + 1;
  const orderBys = issues.map((i) => i.firstOrderBy).filter(Boolean).sort();

  let verdict = 'NO_DATA';
  if (counts.BLOCKED) verdict = 'BLOCKED';
  else if (counts.AT_RISK) verdict = 'AT_RISK';
  else if (counts.READY) verdict = 'READY';

  return {
    verdict,
    issuesChecked: issues.length,
    counts,
    averageScore: scored.length ? Math.round(scored.reduce((s, i) => s + i.score, 0) / scored.length) : null,
    criticalParts: issues.reduce((s, i) => s + (i.critical || 0), 0),
    highParts: issues.reduce((s, i) => s + (i.high || 0), 0),
    earliestOrderBy: orderBys[0] || null,
    issues,
  };
}

function pick(r) {
  return {
    verdict: r.verdict,
    score: r.score,
    critical: r.counts ? r.counts.critical : 0,
    high: r.counts ? r.counts.high : 0,
    parts: r.activeLines,
    firstOrderBy: r.firstOrderBy || null,
    buildDate: r.buildDate || null,
    analysedOn: r.analysedOn,
    topRisk: r.topRisk || null,
  };
}
