import React, { useEffect, useState } from 'react';
import ForgeReconciler, {
  Button,
  DynamicTable,
  Heading,
  Inline,
  Label,
  Link,
  Lozenge,
  SectionMessage,
  Spinner,
  Stack,
  Text,
  Textfield,
  useProductContext,
} from '@forge/react';
import { invoke } from '@forge/bridge';

const VERDICT = {
  READY: { appearance: 'success', label: 'Ready' },
  AT_RISK: { appearance: 'moved', label: 'At risk' },
  BLOCKED: { appearance: 'removed', label: 'Blocked' },
  NO_DATA: { appearance: 'default', label: 'No BOM' },
};

const HEAD = {
  cells: [
    { key: 'issue', content: 'Issue' },
    { key: 'verdict', content: 'Verdict' },
    { key: 'score', content: 'Score' },
    { key: 'build', content: 'Build date' },
    { key: 'order', content: 'First order-by' },
    { key: 'risk', content: 'Top risk' },
  ],
};

// invoke() rejects on timeouts and platform failures; show that instead of spinning forever.
const errorText = (e) => (e && e.message) || 'The request failed or timed out. Try again.';

const SETTING_FIELDS = [
  ['leadTimeThresholdWeeks', 'Long lead-time threshold (weeks)'],
  ['orderBufferDays', 'Receiving and kitting buffer (days)'],
  ['attritionPercent', 'Attrition / spares (%)'],
  ['defaultBuildQuantity', 'Default build quantity'],
];

const App = () => {
  const context = useProductContext();
  const projectKey = context?.extension?.project?.key;
  const [data, setData] = useState(null);
  const [settings, setSettings] = useState({});
  const [busy, setBusy] = useState(null);
  const [message, setMessage] = useState(null);
  const [jql, setJql] = useState('');

  const load = async () => {
    try {
      const res = await invoke('getDashboard');
      if (res.ok) {
        setData(res.data);
        setSettings(Object.fromEntries(SETTING_FIELDS.map(([k]) => [k, String(res.data.settings[k])])));
      } else setMessage({ appearance: 'error', body: res.error });
    } catch (e) {
      setMessage({ appearance: 'error', body: errorText(e) });
    }
  };

  useEffect(() => {
    if (projectKey) load();
  }, [projectKey]);

  const rescan = async () => {
    setBusy('scan');
    setMessage(null);
    try {
      const res = await invoke('rescanProject', { jql: jql || undefined });
      if (res.ok) {
        await load();
        setMessage({ appearance: 'success', body: `Checked ${res.data.issuesChecked} issue(s) with: ${res.data.jql}` });
      } else setMessage({ appearance: 'error', body: res.error });
    } catch (e) {
      setMessage({ appearance: 'error', body: errorText(e) });
    } finally {
      setBusy(null);
    }
  };

  const save = async () => {
    setBusy('save');
    try {
      const res = await invoke('saveSettings', { settings });
      setMessage(res.ok ? { appearance: 'success', body: 'Rules saved. Choose Re-scan to re-check the issues with them.' } : { appearance: 'error', body: res.error });
    } catch (e) {
      setMessage({ appearance: 'error', body: errorText(e) });
    } finally {
      setBusy(null);
    }
  };

  if (!data && !message) return <Spinner label="Loading build readiness" />;

  const rows = (data ? data.issues : []).map((i) => {
    const v = VERDICT[i.verdict] || VERDICT.NO_DATA;
    return {
      key: i.issueKey,
      cells: [
        { key: 'issue', content: `${i.issueKey} ${i.title || ''}` },
        { key: 'verdict', content: <Lozenge appearance={v.appearance}>{v.label}</Lozenge> },
        { key: 'score', content: i.score === null || i.score === undefined ? '-' : String(i.score) },
        { key: 'build', content: i.buildDate || '-' },
        { key: 'order', content: i.firstOrderBy || '-' },
        { key: 'risk', content: i.topRisk || i.error || '-' },
      ],
    };
  });

  return (
    <Stack space="space.300">
      <Heading size="large">Build readiness</Heading>
      {message && (
        <SectionMessage appearance={message.appearance}>
          <Text>{message.body}</Text>
        </SectionMessage>
      )}
      {data && (
        <Inline space="space.200" shouldWrap>
          <Text>Overall:</Text>
          <Lozenge appearance={(VERDICT[data.verdict] || VERDICT.NO_DATA).appearance} isBold>
            {(VERDICT[data.verdict] || VERDICT.NO_DATA).label}
          </Lozenge>
          <Text>
            {data.issuesChecked} hardware issue(s), average score {data.averageScore === null ? '-' : data.averageScore}, {data.criticalParts} critical
            and {data.highParts} high-risk parts. Earliest order-by: {data.earliestOrderBy || '-'}.
          </Text>
        </Inline>
      )}
      <DynamicTable head={HEAD} rows={rows} rowsPerPage={20} emptyView="No BOMs checked yet. Open an issue with a BOM and choose Check BOM, or re-scan below." />
      <Stack space="space.100">
        <Label labelFor="br-jql">Re-scan issues (optional JQL; default: open issues in this project with attachments or the label bom)</Label>
        <Inline space="space.100">
          <Textfield id="br-jql" value={jql} placeholder={'sprint in openSprints() AND labels = hardware'} onChange={(e) => setJql(e.target.value)} />
          <Button appearance="primary" onClick={rescan} isDisabled={!!busy}>
            {busy === 'scan' ? 'Scanning...' : 'Re-scan'}
          </Button>
        </Inline>
      </Stack>
      <Heading size="small">Rules for this project</Heading>
      <Inline space="space.200" shouldWrap alignBlock="end">
        {SETTING_FIELDS.map(([key, label]) => (
          <Stack space="space.050" key={key}>
            <Label labelFor={`br-${key}`}>{label}</Label>
            <Textfield
              id={`br-${key}`}
              type="number"
              width={120}
              value={settings[key] || ''}
              onChange={(e) => setSettings({ ...settings, [key]: e.target.value })}
            />
          </Stack>
        ))}
        <Button onClick={save} isDisabled={!!busy}>
          {busy === 'save' ? 'Saving...' : 'Save rules'}
        </Button>
      </Inline>
      <Text size="small" color="color.text.subtlest">
        <Link href="https://rytrix.co.ke" openNewTab>
          Built by Rytrix
        </Link>
      </Text>
    </Stack>
  );
};

ForgeReconciler.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
