import React, { useEffect, useState } from 'react';
import ForgeReconciler, {
  Badge,
  Box,
  ButtonGroup,
  Button,
  DatePicker,
  DonutChart,
  DynamicTable,
  Heading,
  Inline,
  Label,
  Link,
  Lozenge,
  ProgressBar,
  SectionMessage,
  Spinner,
  Stack,
  Tab,
  TabList,
  TabPanel,
  Tabs,
  Text,
  TextArea,
  Textfield,
  useProductContext,
  xcss,
} from '@forge/react';
import { invoke, view } from '@forge/bridge';
import { formatMoney } from '../core/format.js';

const VERDICT = {
  READY: { appearance: 'success', label: 'Ready to build' },
  AT_RISK: { appearance: 'moved', label: 'At risk' },
  BLOCKED: { appearance: 'removed', label: 'Blocked' },
  NO_DATA: { appearance: 'default', label: 'No data' },
};
const LEVEL = {
  critical: { appearance: 'removed', label: 'Critical' },
  high: { appearance: 'moved', label: 'High' },
  medium: { appearance: 'inprogress', label: 'Medium' },
  low: { appearance: 'default', label: 'Low' },
  ok: { appearance: 'success', label: 'Clear' },
  dnp: { appearance: 'default', label: 'DNP' },
};

// Chart colours that match the risk lozenges: red, orange, blue, grey, green (Atlassian palette hex values;
// the chart does not resolve design-token names).
const RISK_COLORS = [
  { key: 'Critical', value: '#E2483D' },
  { key: 'High', value: '#F38A3F' },
  { key: 'Medium', value: '#357DE8' },
  { key: 'Low', value: '#8590A2' },
  { key: 'Clear', value: '#22A06B' },
];

// On a phone the six-column table is wider than the panel: let it scroll sideways instead of being cut off.
const tableScroll = xcss({ overflowX: 'auto' });
// On a phone the table scrolls sideways instead of squeezing the Why column into very tall rows.
const tableMin = xcss({ minWidth: '680px' });

const partLabel = (l) => l.mpn || l.supplierPn || l.value || `Line ${l.line}`;

// invoke() rejects on timeouts and platform failures; show that instead of spinning forever.
const errorText = (e) => (e && e.message) || 'The request failed or timed out. Try again.';

function riskRows(lines, onlyRisky) {
  return lines
    .filter((l) => (onlyRisky ? !['ok', 'dnp'].includes(l.level) : true))
    .map((l) => ({
      key: `line-${l.line}`,
      cells: [
        { key: 'part', content: partLabel(l) },
        { key: 'level', content: <Lozenge appearance={LEVEL[l.level].appearance}>{LEVEL[l.level].label}</Lozenge> },
        { key: 'need', content: String(l.needQty) },
        { key: 'lead', content: typeof l.leadTimeWeeks === 'number' ? `${l.leadTimeWeeks} wk` : '-' },
        { key: 'orderBy', content: l.orderBy || '-' },
        { key: 'why', content: l.risks.length ? l.risks.map((r) => r.message).join(' ') : 'No issues found' },
      ],
    }));
}

const TABLE_HEAD = {
  cells: [
    { key: 'part', content: 'Part', width: 20 },
    { key: 'level', content: 'Risk', width: 12 },
    { key: 'need', content: 'Need', width: 7 },
    { key: 'lead', content: 'Lead', width: 8 },
    { key: 'orderBy', content: 'Order by', width: 14 },
    { key: 'why', content: 'Why', width: 39 },
  ],
};

function Summary({ result }) {
  const a = result.analysis;
  const s = a.summary;
  const v = VERDICT[s.verdict] || VERDICT.NO_DATA;
  const chartData = [
    { level: 'Critical', count: s.counts.critical },
    { level: 'High', count: s.counts.high },
    { level: 'Medium', count: s.counts.medium },
    { level: 'Low', count: s.counts.low },
    { level: 'Clear', count: s.counts.ok },
  ].filter((d) => d.count > 0);

  return (
    <Stack space="space.150">
      <Inline space="space.100" alignBlock="center" shouldWrap>
        <Lozenge appearance={v.appearance} isBold>
          {v.label}
        </Lozenge>
        <Text>
          {s.verdict === 'NO_DATA' ? 'Not scored (no sourcing data)' : `Readiness ${s.score}/100`} for {a.buildQuantity} units{a.buildDate ? `, build on ${a.buildDate}` : ', no build date set'}
        </Text>
      </Inline>
      <ProgressBar value={s.score / 100} appearance={s.verdict === 'READY' ? 'success' : 'default'} ariaLabel="Readiness score" />
      <Inline space="space.200" shouldWrap>
        <Inline space="space.050" alignBlock="center">
          <Text>Critical</Text>
          <Badge appearance="important">{s.counts.critical}</Badge>
        </Inline>
        <Inline space="space.050" alignBlock="center">
          <Text>High</Text>
          <Badge appearance="primary">{s.counts.high}</Badge>
        </Inline>
        <Inline space="space.050" alignBlock="center">
          <Text>Medium</Text>
          <Badge>{s.counts.medium}</Badge>
        </Inline>
        <Inline space="space.050" alignBlock="center">
          <Text>Clear</Text>
          <Badge appearance="added">{s.counts.ok}</Badge>
        </Inline>
      </Inline>
      {chartData.length > 1 && (
        <DonutChart data={chartData} colorAccessor="level" valueAccessor="count" labelAccessor="level" title="Parts by risk" height={220} colorPalette={RISK_COLORS} />
      )}
      <Text>
        Source: {result.source.name}. Longest lead time: {s.longestLeadWeeks === null ? 'unknown' : `${s.longestLeadWeeks} weeks`}.
        {s.firstOrderBy ? ` First order-by date: ${s.firstOrderBy}.` : ''}
        {s.estimatedCost !== null ? ` Estimated parts cost: ${formatMoney(s.estimatedCost, result.currency)}.` : ''}
      </Text>
    </Stack>
  );
}

const App = () => {
  const context = useProductContext();
  const issueKey = context?.extension?.issue?.key;
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(null);
  const [result, setResult] = useState(null);
  const [message, setMessage] = useState(null);
  const [buildQuantity, setBuildQuantity] = useState('');
  const [buildDate, setBuildDate] = useState('');
  const [dueDate, setDueDate] = useState(null);
  const [savedDate, setSavedDate] = useState(null);
  const [showPaste, setShowPaste] = useState(false);
  const [pasteText, setPasteText] = useState('');
  const [hasPasted, setHasPasted] = useState(false);

  useEffect(() => {
    if (!issueKey) return;
    (async () => {
      try {
        const res = await invoke('getPanelState');
        if (res.ok) {
          setResult(res.data.last);
          if (res.data.options.buildQuantity) setBuildQuantity(String(res.data.options.buildQuantity));
          setDueDate(res.data.dueDate || null);
          setSavedDate(res.data.options.buildDate || null);
          setBuildDate(res.data.options.buildDate || res.data.dueDate || '');
          setHasPasted(Boolean(res.data.hasPastedBom));
        } else {
          setMessage({ appearance: 'error', title: 'Could not load BuildReady', body: res.error });
        }
      } catch (e) {
        setMessage({ appearance: 'error', title: 'Could not load BuildReady', body: errorText(e) });
      } finally {
        setLoading(false);
      }
    })();
  }, [issueKey]);

  // Send a build date only when it is not just the issue's due date, so a later due-date change still applies.
  const dateToSend = () => (buildDate && (buildDate !== dueDate || savedDate) ? buildDate : undefined);

  const run = async (name, fnKey, payload, onData) => {
    setBusy(name);
    setMessage(null);
    try {
      const res = await invoke(fnKey, payload);
      if (res.ok) await onData(res.data);
      else setMessage({ appearance: 'error', title: 'BuildReady could not finish', body: res.error });
    } catch (e) {
      setMessage({ appearance: 'error', title: 'BuildReady could not finish', body: errorText(e) });
    } finally {
      setBusy(null);
    }
  };

  const analyze = () =>
    run('analyze', 'analyze', { buildQuantity: buildQuantity ? Number(buildQuantity) : undefined, buildDate: dateToSend() }, (data) => {
      setResult(data);
      if (data.warnings.length) setMessage({ appearance: 'warning', title: 'Read with warnings', body: data.warnings.slice(0, 3).join(' ') });
    });

  const createSubtasks = (scope) =>
    run(`subtasks-${scope}`, 'createSubtasks', { scope, sample: result?.source?.sample, buildQuantity: result?.analysis?.buildQuantity, buildDate: result?.analysis?.buildDate }, async (data) => {
      let refreshFailed = false;
      if (data.created.length) { try { await view.refresh(); } catch { refreshFailed = true; } }
      const made = data.created.map((c) => c.key).join(', ');
      setMessage({
        appearance: data.failed.length ? 'warning' : 'success',
        title: `${data.created.length} part sub-task${data.created.length === 1 ? '' : 's'} created`,
        body:
          (made ? `Created ${made}. ` : 'Nothing new to create. ') +
          (data.skippedExisting.length ? `${data.skippedExisting.length} part(s) already tracked. ` : '') +
          (data.failed.length ? `${data.failed.length} failed: ${data.failed[0].reason}` : '') +
          (refreshFailed ? ' Refresh the page to see them under Subtasks.' : ''),
      });
    });

  const loadSample = (sample) =>
    run('sample', 'analyzeSample', { sample, buildQuantity: buildQuantity ? Number(buildQuantity) : undefined, buildDate: dateToSend() }, (data) => {
      setResult(data);
      if (data.warnings.length) setMessage({ appearance: 'warning', title: 'Read with warnings', body: data.warnings.slice(0, 3).join(' ') });
    });

  const postComment = () =>
    run('comment', 'postComment', {}, (data) =>
      setMessage({ appearance: 'success', title: 'Readiness check posted', body: `Posted as a comment (verdict ${data.verdict}, score ${data.score}).` }),
    );

  const savePaste = async () => {
    await run('paste', 'savePastedBom', { text: pasteText }, (data) => {
      setResult(data);
      setShowPaste(false);
    });
    // The text is stored even when it cannot be read, so offer to clear it either way.
    setHasPasted(true);
  };

  const clearPaste = () =>
    run('clear-paste', 'clearPastedBom', {}, () => {
      setHasPasted(false);
      setMessage({ appearance: 'information', title: 'Pasted BOM cleared', body: 'Choose Re-check BOM to read the attached file or the description table instead.' });
    });

  if (loading) return <Spinner label="Loading BuildReady" />;

  return (
    <Stack space="space.200">
      {message && (
        <SectionMessage appearance={message.appearance} title={message.title}>
          <Text>{message.body}</Text>
        </SectionMessage>
      )}

      <Inline space="space.150" alignBlock="end" shouldWrap>
        <Stack space="space.050">
          <Label labelFor="br-qty">Build quantity</Label>
          <Textfield id="br-qty" type="number" width={110} value={buildQuantity} placeholder="10" onChange={(e) => setBuildQuantity(e.target.value)} />
        </Stack>
        <Stack space="space.050">
          <Label labelFor="br-date">Build date (defaults to due date)</Label>
          <DatePicker id="br-date" value={buildDate} placeholder={dueDate ? 'Due date' : 'Pick a build date'} onChange={(v) => setBuildDate(v || '')} />
        </Stack>
        <Button appearance="primary" onClick={analyze} isDisabled={!!busy}>
          {busy === 'analyze' ? 'Checking...' : result ? 'Re-check BOM' : 'Check BOM'}
        </Button>
      </Inline>

      {!result && (
        <SectionMessage appearance="information" title="No BOM checked yet">
          <Text>
            Attach your BOM as a .csv (KiCad, Altium, JLCPCB/LCSC, Digi-Key or Mouser exports work), add a BOM table to the
            description, or paste one below. Then choose Check BOM.
          </Text>
        </SectionMessage>
      )}

      {result && (
        <Stack space="space.200">
          {result.source.type === "sample" && <SectionMessage appearance="information" title="Sample data"><Text>This is bundled demonstration data, not an attachment on this issue.</Text></SectionMessage>}
          {result.analysis.warnings?.length > 0 && <SectionMessage appearance="warning" title="Missing sourcing data"><Text>{result.analysis.warnings.join(' ')}</Text></SectionMessage>}
          <Summary result={result} />
          <Inline space="space.100" shouldWrap>
            <Button onClick={() => createSubtasks('risky')} isDisabled={!!busy}>
              {busy === 'subtasks-risky' ? 'Creating...' : 'Track risky parts as sub-tasks'}
            </Button>
            <Button onClick={() => createSubtasks('all')} isDisabled={!!busy}>
              {busy === 'subtasks-all' ? 'Creating...' : 'Track every part'}
            </Button>
            <Button onClick={postComment} isDisabled={!!busy || result.source.type === 'sample'}>
              {busy === 'comment' ? 'Posting...' : 'Post readiness check'}
            </Button>
          </Inline>
          <Tabs id="br-tabs">
            <TabList>
              <Tab>Risks</Tab>
              <Tab>All parts</Tab>
              <Tab>Next steps</Tab>
            </TabList>
            <TabPanel>
              <Box xcss={tableScroll}><Box xcss={tableMin}><DynamicTable head={TABLE_HEAD} rows={riskRows(result.analysis.lines, true)} rowsPerPage={10} emptyView="No risky parts." /></Box></Box>
            </TabPanel>
            <TabPanel>
              <Box xcss={tableScroll}><Box xcss={tableMin}><DynamicTable head={TABLE_HEAD} rows={riskRows(result.analysis.lines, false)} rowsPerPage={15} /></Box></Box>
            </TabPanel>
            <TabPanel>
              <Stack space="space.100">
                {result.analysis.recommendations.map((r, i) => (
                  <Text key={`rec-${i}`}>{`${i + 1}. ${r}`}</Text>
                ))}
              </Stack>
            </TabPanel>
          </Tabs>
        </Stack>
      )}

      <Stack space="space.100">
        <Text>Try with a sample BOM</Text>
        <ButtonGroup label="Choose a sample BOM">
          <Button onClick={() => loadSample('esp32')} isDisabled={!!busy}>ESP32 sensor node</Button>
          <Button onClick={() => loadSample('lora')} isDisabled={!!busy}>LoRa gateway</Button>
        </ButtonGroup>
        <Inline space="space.100" shouldWrap>
          <Button appearance="subtle" onClick={() => setShowPaste(!showPaste)}>
            {showPaste ? 'Hide paste box' : 'Paste a BOM instead'}
          </Button>
          {hasPasted && (
            <Button appearance="subtle" onClick={clearPaste} isDisabled={!!busy}>
              {busy === 'clear-paste' ? 'Clearing...' : 'Clear pasted BOM'}
            </Button>
          )}
        </Inline>
        {showPaste && (
          <Stack space="space.100">
            <TextArea
              isMonospaced
              minimumRows={6}
              placeholder={'Designator,MPN,Qty,Supplier,Lead time (weeks),Stock,Lifecycle\nU1,ESP32-S3-WROOM-1-N8R8,1,LCSC;Mouser,12,450,Active'}
              value={pasteText}
              onChange={(e) => setPasteText(e.target.value)}
            />
            <Button appearance="primary" onClick={savePaste} isDisabled={!!busy || !pasteText.trim()}>
              {busy === 'paste' ? 'Checking...' : 'Save and check pasted BOM'}
            </Button>
          </Stack>
        )}
      </Stack>
      <Heading size="xxsmall">Ask the BuildReady agent in Rovo Chat for a sprint-wide build check.</Heading>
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
