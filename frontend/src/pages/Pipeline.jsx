import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { Play, Upload, CheckCircle2, ShieldCheck, Edit2, Save, FileSpreadsheet, Activity, Clock, AlertTriangle, Database, RefreshCw, Link as LinkIcon, AlertCircle, ShieldAlert } from 'lucide-react';
import { ErrorAlert } from '../components/ErrorAlert';

export const Pipeline = () => {
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState(null);
  const [logs, setLogs] = useState(null);
  const [uploadFile, setUploadFile] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [quarantineRecords, setQuarantineRecords] = useState([]);
  const [resyncMsg, setResyncMsg] = useState('');

  const [selectedDataset, setSelectedDataset] = useState('dataset_2');
  const [resetFact, setResetFact] = useState(true);

  // Manager & Employee Linked Exemption Form State
  const [overrideTckId, setOverrideTckId] = useState('TCK-8012');
  const [overrideEmpId, setOverrideEmpId] = useState('EMP-1009');
  const [overrideFlag, setOverrideFlag] = useState('Y');
  const [overrideClass, setOverrideClass] = useState('Cross-Border');
  const [overrideReason, setOverrideReason] = useState('Manager approved Business Class upgrade for international tech symposium');
  const [overrideMsg, setOverrideMsg] = useState('');
  const [overrideError, setOverrideError] = useState('');
  const [applyingOverride, setApplyingOverride] = useState(false);
  const [exemptionsList, setExemptionsList] = useState([]);
  const [webhookConfig, setWebhookConfig] = useState(null);
  const [governanceLogs, setGovernanceLogs] = useState([]);
  const [webhookMsg, setWebhookMsg] = useState('');

  const fetchPipelineData = () => {
    setLoading(true);
    setFetchError(null);
    Promise.all([
      axios.get('/api/pipeline/audit'),
      axios.get('/api/pipeline/quarantine'),
      axios.get('/api/pipeline/overrides').catch(() => ({ data: [] })),
      axios.get('/api/pipeline/webhook-config').catch(() => ({ data: null })),
      axios.get('/api/pipeline/governance-audit').catch(() => ({ data: [] }))
    ])
      .then(([auditRes, quarRes, ovRes, whRes, govRes]) => {
        setAuditLogs(auditRes.data || []);
        setQuarantineRecords(quarRes.data || []);
        setExemptionsList(ovRes.data || []);
        setWebhookConfig(whRes.data || null);
        setGovernanceLogs(govRes.data || []);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load pipeline audit:', err);
        setFetchError('Unable to load pipeline audit logs from the database.');
        setLoading(false);
      });
  };

  const handleResyncAudit = () => {
    fetchPipelineData();
    setResyncMsg('Pipeline audit & quarantine desk synchronized live with database!');
    setTimeout(() => setResyncMsg(''), 2500);
  };

  useEffect(() => {
    fetchPipelineData();
  }, []);

  const handleFileUpload = (e) => {
    e.preventDefault();
    if (!uploadFile) return;

    const formData = new FormData();
    formData.append('file', uploadFile);

    setRunning(true);
    axios.post('/api/pipeline/upload-csv', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    .then(res => {
      setLogs(res.data);
      setRunning(false);
      setUploadFile(null);
      fetchPipelineData();
    })
    .catch(() => setRunning(false));
  };

  const handleApplyOverride = (e) => {
    e.preventDefault();
    setApplyingOverride(true);
    setOverrideMsg('');
    setOverrideError('');
    axios.post('/api/pipeline/override', {
      ticket_id: overrideTckId.trim(),
      employee_id: overrideEmpId.trim(),
      override_travelled_flag: overrideFlag,
      override_classification: overrideClass,
      override_summary: `${overrideClass} (Manager Policy Exemption)`,
      override_reason: overrideReason
    })
    .then(res => {
      setApplyingOverride(false);
      setOverrideMsg(res.data?.message || `Exemption linked successfully! Ticket ${overrideTckId} for Employee ${overrideEmpId} updated live in Employee Portal & vw_travel.`);
      fetchPipelineData();
    })
    .catch((err) => {
      setApplyingOverride(false);
      const detail = err?.response?.data?.detail;
      setOverrideError(typeof detail === 'string' ? detail : 'Failed to link exemption. Verify Target Ticket ID and Linked Employee ID.');
    });
  };

  const triggerDatasetRun = (datasetName = selectedDataset, isReset = resetFact) => {
    setRunning(true);
    axios.post('/api/pipeline/run', { dataset: datasetName, reset_fact: isReset })
      .then(res => {
        setLogs(res.data);
        setRunning(false);
        fetchPipelineData();
      })
      .catch((err) => {
        console.error('Failed to trigger dataset pipeline:', err);
        setRunning(false);
      });
  };

  return (
    <div className="p-6 space-y-6">
      {fetchError && (
        <ErrorAlert
          message={fetchError}
          onRetry={fetchPipelineData}
        />
      )}
      {/* Top Banner & File Upload Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Run Pipeline & CSV Ingestion */}
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
            <Database className="w-5 h-5 text-blue-600" />
            <div>
              <h3 className="font-bold text-base text-slate-900 dark:text-white">Continuous Ingestion & Governed Pipeline</h3>
              <p className="text-[11px] text-slate-500">Select any batch dataset or upload new CSV to dynamically update the entire app & Power BI</p>
            </div>
          </div>

          {/* Quick Dataset Selector */}
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-700 space-y-3">
            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
              Select Operating Data File:
            </label>
            <select
              value={selectedDataset}
              onChange={(e) => setSelectedDataset(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-600 text-slate-900 dark:text-white font-semibold text-xs focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
            >
              <option value="dataset_1">Dataset 1 (150 Employees • 5 Null Allowances)</option>
              <option value="dataset_2">Dataset 2 (100 Employees • 3 Null Allowances)</option>
              <option value="dataset_3">Dataset 3 (50 Employees • 2 Null Allowances)</option>
            </select>

            <div className="flex items-center gap-2 pt-1">
              <input
                type="checkbox"
                id="resetFactCheck"
                checked={resetFact}
                onChange={(e) => setResetFact(e.target.checked)}
                className="rounded border-slate-300 text-blue-600 focus:ring-blue-500 cursor-pointer"
              />
              <label htmlFor="resetFactCheck" className="text-[11px] text-slate-600 dark:text-slate-400 cursor-pointer font-medium">
                Isolate to selected dataset only (Clear previous records)
              </label>
            </div>

            <button
              type="button"
              onClick={() => triggerDatasetRun(selectedDataset, resetFact)}
              disabled={running}
              className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs shadow-md transition-all flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
            >
              <Play className="w-4 h-4 fill-current" />
              <span>{running ? 'Executing Governed Pipeline...' : 'Run Pipeline on Selected Dataset'}</span>
            </button>
          </div>

          <form onSubmit={handleFileUpload} className="space-y-3 pt-1 border-t border-slate-100 dark:border-slate-700">
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
              Or Upload Custom Vendor/Partner Ticketing CSV:
            </label>
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setUploadFile(e.target.files[0])}
              className="w-full text-xs text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 dark:file:bg-blue-950/50 dark:file:text-blue-400 cursor-pointer"
            />

            <button
              type="submit"
              disabled={!uploadFile || running}
              className={`w-full py-2.5 rounded-xl font-bold text-xs shadow-md transition-all flex items-center justify-center gap-2 ${
                uploadFile && !running
                  ? 'bg-indigo-600 hover:bg-indigo-500 text-white cursor-pointer'
                  : 'bg-slate-200 dark:bg-slate-700 text-slate-400 cursor-not-allowed'
              }`}
            >
              <Upload className="w-4 h-4" />
              <span>{running ? 'Ingesting & Validating Dataset...' : 'Upload & Process Custom CSV'}</span>
            </button>
          </form>

          {/* Automated GDS Webhook (M2M Auto-Sync) */}
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-700 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-xs font-bold text-slate-900 dark:text-white">Automated GDS Webhook (Amadeus / Sabre / Concur)</p>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  Machine-to-machine endpoint <code className="text-blue-600 dark:text-blue-400 font-mono">POST /api/pipeline/ingest-webhook</code> via <code className="font-mono">X-API-Key</code>
                </p>
              </div>
              <button
                type="button"
                disabled={running}
                onClick={async () => {
                  setRunning(true);
                  setWebhookMsg('');
                  try {
                    const res = await axios.post('/api/pipeline/ingest-webhook', { source: 'Amadeus_GDS' });
                    setLogs(res.data?.pipeline_result || null);
                    setWebhookMsg(`Automated GDS Webhook synced ${res.data?.records_received || 2} live bookings into PostgreSQL.`);
                    fetchPipelineData();
                  } catch {
                    setWebhookMsg('Webhook simulation failed.');
                  } finally {
                    setRunning(false);
                  }
                }}
                className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs shadow-sm cursor-pointer disabled:opacity-50"
              >
                Simulate Vendor Auto-Sync
              </button>
            </div>
            {webhookConfig && (
              <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400 break-all">
                Endpoint: <span className="text-slate-700 dark:text-slate-200">{webhookConfig.webhook_url}</span> | Key: <span className="text-amber-600 dark:text-amber-300">{webhookConfig.api_key}</span>
              </div>
            )}
            {webhookMsg && (
              <p className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">{webhookMsg}</p>
            )}
          </div>

          {logs && (
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs space-y-1 font-mono">
              <p className="text-emerald-600 font-bold">✓ Ingestion & SCD2 Enrichment Complete</p>
              <p className="text-slate-600 dark:text-slate-300">Batch ID: {logs.batch_id}</p>
              <p className="text-slate-600 dark:text-slate-300">Published to Fact: {logs.fact_records_published} records</p>
              <p className="text-slate-600 dark:text-slate-300">Quarantined: {logs.records_quarantined || 0} bad records</p>
            </div>
          )}
        </div>

        {/* Manager & Employee Policy Exemption Link */}
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
            <LinkIcon className="w-5 h-5 text-purple-600" />
            <h3 className="font-bold text-base text-slate-900 dark:text-white">Manager & Employee Policy Exemption Link</h3>
          </div>

          {overrideMsg && (
            <div className="p-3 rounded-xl bg-purple-50 dark:bg-purple-950/40 text-purple-800 dark:text-purple-200 text-xs font-semibold flex items-center gap-2 border border-purple-200 dark:border-purple-800">
              <CheckCircle2 className="w-4 h-4 text-purple-600 shrink-0" />
              <span>{overrideMsg}</span>
            </div>
          )}

          {overrideError && (
            <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-200 text-xs font-semibold flex items-center gap-2 border border-rose-200 dark:border-rose-800">
              <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
              <span>{overrideError}</span>
            </div>
          )}

          <form onSubmit={handleApplyOverride} className="space-y-3 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-600 dark:text-slate-300 font-semibold mb-1">Target Ticket ID</label>
                <input
                  type="text"
                  required
                  value={overrideTckId}
                  onChange={(e) => setOverrideTckId(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white font-mono font-bold"
                />
              </div>

              <div>
                <label className="block text-slate-600 dark:text-slate-300 font-semibold mb-1">Linked Employee ID</label>
                <input
                  type="text"
                  required
                  value={overrideEmpId}
                  onChange={(e) => setOverrideEmpId(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white font-mono font-bold"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-600 dark:text-slate-300 font-semibold mb-1">Travelled Flag Exemption</label>
                <select
                  value={overrideFlag}
                  onChange={(e) => setOverrideFlag(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white font-bold"
                >
                  <option value="Y">Y - Mark as Travelled (Count in Spend)</option>
                  <option value="N">N - Mark as Non-Travelled / Refunded</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-600 dark:text-slate-300 font-semibold mb-1">Trip Classification</label>
                <select
                  value={overrideClass}
                  onChange={(e) => setOverrideClass(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white font-bold"
                >
                  <option value="Cross-Border">Cross-Border (International)</option>
                  <option value="Domestic">Domestic</option>
                  <option value="Multi-Country">Multi-Country</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-slate-600 dark:text-slate-300 font-semibold mb-1">Official Policy Exemption Reason</label>
              <input
                type="text"
                required
                value={overrideReason}
                onChange={(e) => setOverrideReason(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white"
              />
            </div>

            <button
              type="submit"
              disabled={applyingOverride}
              className="w-full py-2.5 rounded-xl bg-purple-600 hover:bg-purple-700 disabled:opacity-60 text-white font-semibold text-xs shadow-md transition-all flex items-center justify-center gap-1.5"
            >
              <Save className="w-4 h-4" />
              <span>{applyingOverride ? 'Linking & Publishing...' : 'Link Exemption & Publish to Employee Portal'}</span>
            </button>
          </form>
        </div>
      </div>

      {/* Bad-Record Quarantine Isolation Desk */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <h4 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-amber-500" />
            <span>Bad-Record Quarantine Isolation Desk</span>
          </h4>
          <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-amber-50 text-amber-800 dark:bg-amber-950/40 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
            {quarantineRecords.length} Quarantined Records
          </span>
        </div>

        {quarantineRecords.length === 0 ? (
          <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 text-emerald-800 dark:text-emerald-200 text-xs font-semibold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>Zero bad records quarantined. 100% of vendor records passed schema constraint validations.</span>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-700">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-100 dark:bg-slate-900 text-slate-600 dark:text-slate-400 font-semibold uppercase">
                <tr>
                  <th className="p-3">Ticket ID</th>
                  <th className="p-3">Batch ID</th>
                  <th className="p-3">Error Type</th>
                  <th className="p-3">Rejection Reason</th>
                  <th className="p-3">Source File</th>
                  <th className="p-3 text-right">Quarantined At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-700 font-mono">
                {quarantineRecords.map((q) => (
                  <tr key={q.id} className="hover:bg-slate-50 dark:hover:bg-slate-700/50">
                    <td className="p-3 font-bold text-amber-600">{q.ticket_id}</td>
                    <td className="p-3 text-slate-600 dark:text-slate-300">{q.batch_id}</td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-900/60 dark:text-amber-200">
                        {q.error_type}
                      </span>
                    </td>
                    <td className="p-3 font-sans text-slate-700 dark:text-slate-300">{q.error_message}</td>
                    <td className="p-3 text-slate-500">{q.source_file}</td>
                    <td className="p-3 text-right text-slate-400">{q.quarantined_at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Active Linked Policy Exemptions Log */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-3">
        <h4 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <LinkIcon className="w-4 h-4 text-purple-600" />
          <span>Active Linked Manager & Employee Policy Exemptions</span>
        </h4>
        <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-700">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100 dark:bg-slate-900 text-slate-600 dark:text-slate-400 font-semibold uppercase">
              <tr>
                <th className="p-3">Ticket ID</th>
                <th className="p-3">Employee ID & Name</th>
                <th className="p-3">Manager Exemption Reason</th>
                <th className="p-3 text-center">Status</th>
                <th className="p-3 text-right">Published At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
              {exemptionsList.map((ex, idx) => (
                <tr key={idx} className="hover:bg-slate-50 dark:hover:bg-slate-700/50">
                  <td className="p-3 font-mono font-bold text-purple-600 dark:text-purple-400">{ex.ticket_id}</td>
                  <td className="p-3 font-medium text-slate-900 dark:text-white">{ex.employee_name} ({ex.employee_id})</td>
                  <td className="p-3 text-slate-600 dark:text-slate-300">{ex.reason}</td>
                  <td className="p-3 text-center">
                    <span className="px-2.5 py-1 rounded text-[10px] font-bold bg-purple-100 text-purple-800">
                      {ex.status}
                    </span>
                  </td>
                  <td className="p-3 text-right font-mono text-slate-400">{ex.date}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pipeline Audit & Batch Lineage Execution Monitor */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h4 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Activity className="w-5 h-5 text-blue-600" />
            <span>Pipeline Execution Logs & Microsecond Batch Lineage Monitor</span>
          </h4>
          
          <button
            onClick={handleResyncAudit}
            className="px-3.5 py-1.5 rounded-xl bg-blue-50 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400 hover:bg-blue-100 font-bold text-xs flex items-center gap-1.5"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Re-Sync Execution Logs</span>
          </button>
        </div>

        {resyncMsg && (
          <div className="p-3 rounded-xl bg-blue-50 text-blue-800 text-xs font-semibold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-blue-600" />
            <span>{resyncMsg}</span>
          </div>
        )}

        <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-700">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100 dark:bg-slate-900 text-slate-600 dark:text-slate-400 font-semibold uppercase">
              <tr>
                <th className="p-3">Batch ID</th>
                <th className="p-3">Status</th>
                <th className="p-3">Source File</th>
                <th className="p-3 text-center">Received</th>
                <th className="p-3 text-center">Cleaned</th>
                <th className="p-3 text-center">Duplicates Flagged</th>
                <th className="p-3 text-center">Quarantined</th>
                <th className="p-3 text-center">Published</th>
                <th className="p-3">Completed At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
              {auditLogs.map((a) => (
                <tr key={a.batch_id} className="hover:bg-slate-50 dark:hover:bg-slate-700/50">
                  <td className="p-3 font-mono font-bold text-blue-600 dark:text-blue-400">{a.batch_id}</td>
                  <td className="p-3">
                    <span className={`px-2.5 py-1 rounded text-[10px] font-bold ${
                      a.status === 'SUCCESS' ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'
                    }`}>
                      {a.status}
                    </span>
                  </td>
                  <td className="p-3 text-slate-700 dark:text-slate-300 font-medium">{a.source_file}</td>
                  <td className="p-3 text-center font-mono font-bold">{a.records_received}</td>
                  <td className="p-3 text-center font-mono font-bold text-blue-600">{a.records_cleaned}</td>
                  <td className="p-3 text-center font-mono font-bold text-amber-600">{a.records_rejected}</td>
                  <td className="p-3 text-center font-mono font-bold text-rose-500">{a.records_quarantined || 0}</td>
                  <td className="p-3 text-center font-mono font-bold text-emerald-600">{a.records_published}</td>
                  <td className="p-3 text-slate-500 font-mono">{a.completed_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Immutable Governance & Compliance Audit Log */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-700 pb-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-emerald-600" />
            <h3 className="font-bold text-base text-slate-900 dark:text-white">Immutable Governance &amp; Compliance Audit Log</h3>
          </div>
          <span className="text-xs font-mono text-slate-500 dark:text-slate-400">{governanceLogs.length} Recent Events</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100 dark:bg-slate-900 text-slate-600 dark:text-slate-400 font-semibold uppercase">
              <tr>
                <th className="p-3">Action</th>
                <th className="p-3">Actor</th>
                <th className="p-3">Target</th>
                <th className="p-3">Summary</th>
                <th className="p-3">Timestamp (UTC)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
              {governanceLogs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="p-4 text-center text-slate-500 dark:text-slate-400">
                    No governance events logged yet. Dataset switches, CSV uploads, approvals, and webhooks are recorded here automatically.
                  </td>
                </tr>
              ) : governanceLogs.map((g) => (
                <tr key={g.id} className="hover:bg-slate-50 dark:hover:bg-slate-700/40">
                  <td className="p-3">
                    <span className="px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300 font-bold text-[10px]">
                      {g.action_type}
                    </span>
                  </td>
                  <td className="p-3 font-mono text-slate-700 dark:text-slate-300">{g.actor_email}</td>
                  <td className="p-3 font-mono font-bold text-slate-800 dark:text-slate-200">{g.target_id}</td>
                  <td className="p-3 text-slate-600 dark:text-slate-300">{g.summary}</td>
                  <td className="p-3 font-mono text-slate-500">{g.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
