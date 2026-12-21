/** Test doubles for Forge KVS and the Jira REST API. */
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
export const sampleBom = () => readFileSync(path.join(here, '..', 'samples', 'esp32-sensor-node-bom.csv'), 'utf8');

export function fakeKvs() {
  const data = new Map();
  return {
    data,
    async get(k) {
      return data.has(k) ? structuredClone(data.get(k)) : undefined;
    },
    async set(k, v) {
      data.set(k, structuredClone(v));
    },
    async delete(k) {
      data.delete(k);
    },
    query() {
      let prefix = '';
      let limit = 20;
      let start = 0;
      const q = {
        where(_field, clause) {
          prefix = clause.prefix;
          return q;
        },
        limit(n) {
          limit = n;
          return q;
        },
        cursor(c) {
          start = Number(c);
          return q;
        },
        async getMany() {
          const keys = [...data.keys()].filter((k) => k.startsWith(prefix)).sort();
          const slice = keys.slice(start, start + limit);
          const next = start + limit < keys.length ? String(start + limit) : undefined;
          return { results: slice.map((key) => ({ key, value: structuredClone(data.get(key)) })), nextCursor: next };
        },
      };
      return q;
    },
  };
}
export const beginsWith = (prefix) => ({ prefix });

/** Tagged template that mimics @forge/api's route (encodes interpolated values). */
export function route(strings, ...values) {
  return strings.reduce((acc, s, i) => acc + s + (i < values.length ? encodeURIComponent(values[i]) : ''), '');
}

/** Very small in-memory Jira used by the service tests. */
export function fakeJira({ issues = {}, attachments = {}, subtaskTypeId = '10003', bulkErrors = [], createFields = null, projectAdmin = true } = {}) {
  const calls = [];
  let nextId = 100;
  const json = (status, body) => ({ ok: status < 300, status, json: async () => body, text: async () => JSON.stringify(body) });

  async function request(url, opts = {}) {
    const method = opts.method || 'GET';
    calls.push({ method, url, body: opts.body ? JSON.parse(opts.body) : undefined });
    let m;
    if ((m = url.match(/^\/rest\/api\/3\/issue\/([^/?]+)\?fields=/)) && method === 'GET') {
      const issue = issues[decodeURIComponent(m[1])];
      return issue ? json(200, structuredClone(issue)) : json(404, { errorMessages: ['Issue does not exist'] });
    }
    if ((m = url.match(/^\/rest\/api\/3\/attachment\/content\/([^?]+)(?:\?.*)?$/))) {
      const text = attachments[decodeURIComponent(m[1])];
      return text === undefined ? json(404, {}) : { ok: true, status: 200, text: async () => text };
    }
    if (url.match(/\/issue\/createmeta\/[^/]+\/issuetypes$/)) {
      return json(200, { issueTypes: [{ id: '10001', name: 'Task', subtask: false }, ...(subtaskTypeId ? [{ id: subtaskTypeId, name: 'Subtask', subtask: true }] : [])] });
    }
    if (url.match(/\/issue\/createmeta\/[^/]+\/issuetypes\/[^/?]+\?/)) {
      return json(200, {
        fields: createFields || [
          { fieldId: 'summary' },
          { fieldId: 'duedate' },
          { fieldId: 'labels' },
          { fieldId: 'priority', allowedValues: [{ id: '1', name: 'Highest' }, { id: '2', name: 'High' }, { id: '3', name: 'Medium' }, { id: '4', name: 'Low' }] },
        ],
      });
    }
    if (url === '/rest/api/3/issue/bulk' && method === 'POST') {
      const body = JSON.parse(opts.body);
      const failed = new Set(bulkErrors);
      const created = [];
      const errors = [];
      body.issueUpdates.forEach((u, i) => {
        if (failed.has(i)) {
          errors.push({ status: 400, failedElementNumber: i, elementErrors: { errors: { summary: 'Summary rejected' } } });
          return;
        }
        nextId += 1;
        const key = `${u.fields.project.key}-${nextId}`;
        created.push({ id: String(nextId), key });
        const parent = issues[u.fields.parent.key];
        parent.fields.subtasks = [...(parent.fields.subtasks || []), { key, fields: { summary: u.fields.summary } }];
      });
      // Like Jira: HTTP 400 when every issue in the request fails.
      return json(created.length === 0 && errors.length ? 400 : 201, { issues: created, errors });
    }
    if ((m = url.match(/^\/rest\/api\/3\/issue\/([^/]+)\/comment$/)) && method === 'POST') {
      return json(201, { id: '5001' });
    }
    if (url.startsWith('/rest/api/3/mypermissions?') && method === 'GET') {
      return json(200, { permissions: { ADMINISTER_PROJECTS: { havePermission: projectAdmin }, ADMINISTER: { havePermission: false } } });
    }
    if (url === '/rest/api/3/search/jql' && method === 'POST') {
      const list = Object.values(issues).filter((i) => !i.fields.issuetype.subtask);
      return json(200, { issues: list.map((i) => ({ key: i.key, fields: { summary: i.fields.summary } })) });
    }
    return json(404, { errorMessages: [`No fake for ${method} ${url}`] });
  }
  return { request, calls };
}

export function issue(key, fields = {}) {
  return {
    key,
    fields: {
      summary: `Build ${key}`,
      project: { key: key.split('-')[0] },
      issuetype: { name: 'Task', subtask: false },
      attachment: [],
      description: null,
      duedate: null,
      subtasks: [],
      ...fields,
    },
  };
}
