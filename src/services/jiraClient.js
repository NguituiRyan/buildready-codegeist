/**
 * Thin Jira Cloud REST client. `request` and `route` are injected so the
 * same code runs on Forge (api.asUser().requestJira + route from @forge/api)
 * and in unit tests (a fake fetch).
 */

export class JiraError extends Error {
  constructor(message, status, body) {
    super(message);
    this.name = 'JiraError';
    this.status = status;
    this.body = body;
  }
}

const ISSUE_FIELDS = 'summary,attachment,description,duedate,project,issuetype,subtasks,status';
const TEXT_EXTENSIONS = /\.(csv|tsv|txt)$/i;
const MAX_ATTACHMENT_BYTES = 2 * 1024 * 1024;

export function createJiraClient({ request, route, trustedRoute = (path) => path }) {
  async function call(path, options = {}) {
    const res = await request(path, {
      ...options,
      headers: { Accept: 'application/json', ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...(options.headers || {}) },
    });
    if (!res.ok) {
      let body = '';
      try {
        body = await res.text();
      } catch {
        body = '';
      }
      throw new JiraError(`Jira returned ${res.status} for ${options.method || 'GET'} request`, res.status, body.slice(0, 500));
    }
    if (res.status === 204) return null;
    return res.json();
  }

  return {
    getIssue(issueKey) {
      return call(route`/rest/api/3/issue/${issueKey}?fields=${ISSUE_FIELDS}`);
    },

    /** Returns the attachment's text. Jira serves the bytes (via redirect) from this endpoint. */
    async getAttachmentText(attachmentId) {
      let res = await request(route`/rest/api/3/attachment/content/${attachmentId}?redirect=false`, { headers: { Accept: '*/*' }, redirect: 'manual' });
      const follow = async (location) => {
        const url = new URL(location, 'https://jira.invalid');
        if (url.origin !== 'https://jira.invalid' && !url.hostname.endsWith('.atlassian.net') && url.hostname !== 'api.atlassian.com') throw new JiraError('Unsupported attachment redirect', res.status, '');
        return request(trustedRoute(`${url.pathname}${url.search}`), { headers: { Accept: '*/*' } });
      };
      const location = res.headers?.get('location');
      if (location && res.status >= 300 && res.status < 400) res = await follow(location);
      if (!res.ok) throw new JiraError(`Could not download attachment ${attachmentId}`, res.status, '');
      let body = await res.text();
      if (/^https:\/\/[^\s]+$/i.test(body.trim())) {
        res = await follow(body.trim());
        if (!res.ok) throw new JiraError(`Could not download attachment ${attachmentId}`, res.status, '');
        body = await res.text();
      }
      return body;
    },

    async getSubtaskTypeId(projectKey) {
      const data = await call(route`/rest/api/3/issue/createmeta/${projectKey}/issuetypes`);
      const types = (data && (data.issueTypes || data.values)) || [];
      const sub = types.find((t) => t.subtask);
      if (!sub) throw new JiraError(`Project ${projectKey} has no sub-task issue type enabled.`, 400, '');
      return sub.id;
    },

    /** The fields on an issue type's create screen, with allowed values (priority, and so on). */
    async getCreateFields(projectKey, issueTypeId) {
      const data = await call(route`/rest/api/3/issue/createmeta/${projectKey}/issuetypes/${issueTypeId}?maxResults=100`);
      return (data && (data.fields || data.values)) || [];
    },

    bulkCreateIssues(issueUpdates) {
      return call(route`/rest/api/3/issue/bulk`, {
        method: 'POST',
        body: JSON.stringify({ issueUpdates: issueUpdates.map((fields) => ({ fields })) }),
      });
    },

    addComment(issueKey, adfBody) {
      return call(route`/rest/api/3/issue/${issueKey}/comment`, {
        method: 'POST',
        body: JSON.stringify({ body: adfBody }),
      });
    },

    async searchIssues(jql, maxResults = 20) {
      const data = await call(route`/rest/api/3/search/jql`, {
        method: 'POST',
        body: JSON.stringify({ jql, maxResults, fields: ['summary', 'duedate', 'attachment', 'project'] }),
      });
      return (data && data.issues) || [];
    },
  };
}

/** Choose the newest text BOM attachment, preferring file names that mention "bom". */
export function pickBomAttachment(attachments) {
  const candidates = (attachments || []).filter(
    (a) => TEXT_EXTENSIONS.test(a.filename || '') && (a.size === undefined || a.size <= MAX_ATTACHMENT_BYTES),
  );
  if (!candidates.length) return null;
  const byNewest = (a, b) => String(b.created || '').localeCompare(String(a.created || ''));
  const named = candidates.filter((a) => /bom|bill.?of.?materials|parts/i.test(a.filename)).sort(byNewest);
  return named[0] || candidates.sort(byNewest)[0];
}
