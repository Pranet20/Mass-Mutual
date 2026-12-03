import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { useTheme } from '../context/ThemeContext';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { Filter, Calendar, Download, Sliders, CheckCircle2, Eye, ChevronDown, ChevronUp, TrendingUp } from 'lucide-react';
import { ChartSkeleton } from '../components/LoadingSkeleton';
import { ErrorAlert } from '../components/ErrorAlert';

export const Forecasting = () => {
  const { theme } = useTheme();
  const currentYear = new Date().getFullYear();
  const currentQuarter = Math.floor(new Date().getMonth() / 3) + 1;
  const todayIso = new Date().toISOString().slice(0, 10);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState(null);

  // Strict Future-Only Controls: starts on currentYear (2026), with future-only date range beside it
  const [targetYear, setTargetYear] = useState(currentYear);
  const [quarterFilter, setQuarterFilter] = useState('ALL');
  const [fromDate, setFromDate] = useState(todayIso);
  const [toDate, setToDate] = useState(`${currentYear}-12-31`);
  const [policyShiftPct, setPolicyShiftPct] = useState(18);
  const [reclaimPct, setReclaimPct] = useState(85);

  // Actionable Drawers & Recovery Status
  const [showCancelledTickets, setShowCancelledTickets] = useState(false);
  const [showLastMinuteTickets, setShowLastMinuteTickets] = useState(false);
  const [initiatedRecoveryIds, setInitiatedRecoveryIds] = useState(() => {
    try {
      const saved = localStorage.getItem('initiated_recovery_tickets');
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });
  const [actionBanner, setActionBanner] = useState('');

  const isDark = theme === 'dark';
  const gridColor = isDark ? '#334155' : '#e2e8f0';
  const textColor = isDark ? '#94a3b8' : '#64748b';

  const futureYears = [currentYear, currentYear + 1, currentYear + 2, currentYear + 3, currentYear + 4];

  const availableQuarters =
    targetYear === currentYear
      ? [
          { value: 'ALL', label: `Remaining ${currentYear} (Q${currentQuarter}-Q4)` },
          ...[1, 2, 3, 4]
            .filter((q) => q >= currentQuarter)
            .map((q) => ({ value: `Q${q}`, label: `Q${q} ${currentYear} (Future/Current)` })),
        ]
      : [
          { value: 'ALL', label: `All Quarters (Q1–Q4 ${targetYear})` },
          { value: 'Q1', label: `Q1 ${targetYear} Forecast` },
          { value: 'Q2', label: `Q2 ${targetYear} Forecast` },
          { value: 'Q3', label: `Q3 ${targetYear} Forecast` },
          { value: 'Q4', label: `Q4 ${targetYear} Forecast` },
        ];

  const fetchForecast = (yr = targetYear, q = quarterFilter, shift = policyShiftPct) => {
    setLoading((prev) => (data ? prev : true));
    setErrorMsg(null);
    axios
      .get('/api/forecasting', {
        params: {
          target_year: yr,
          target_quarter: q,
          policy_shift_pct: shift,
        },
      })
      .then((res) => {
        setData(res.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load forecasting:', err);
        setErrorMsg(err.response?.data?.detail || 'Unable to retrieve predictive forecasting projections.');
        setLoading(false);
      });
  };

  useEffect(() => {
    // Keep date range strictly within current/future bounds (no past years or past dates)
    const minBound = targetYear === currentYear ? todayIso : `${targetYear}-01-01`;
    const maxBound = `${targetYear}-12-31`;

    if (targetYear === currentYear && quarterFilter !== 'ALL') {
      const qNum = parseInt(quarterFilter.replace('Q', ''), 10);
      if (qNum < currentQuarter) {
        setQuarterFilter('ALL');
        return;
      }
    }

    if (quarterFilter === 'ALL') {
      setFromDate(minBound);
      setToDate(maxBound);
    } else {
      const qRanges = {
        Q1: [`${targetYear}-01-01`, `${targetYear}-03-31`],
        Q2: [`${targetYear}-04-01`, `${targetYear}-06-30`],
        Q3: [`${targetYear}-07-01`, `${targetYear}-09-30`],
        Q4: [`${targetYear}-10-01`, `${targetYear}-12-31`],
      };
      const [qStart, qEnd] = qRanges[quarterFilter] || [minBound, maxBound];
      setFromDate(qStart < minBound ? minBound : qStart);
      setToDate(qEnd);
    }

    fetchForecast(targetYear, quarterFilter, policyShiftPct);
  }, [targetYear, quarterFilter, policyShiftPct]);

  const handleExportCsv = async (endpoint, filename) => {
    try {
      const res = await axios.get(endpoint, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      setActionBanner(`Exported ${filename} successfully.`);
      setTimeout(() => setActionBanner(''), 3500);
    } catch {
      alert(`Failed to export ${filename}.`);
    }
  };

  const toggleRecoveryClaim = (ticketId) => {
    const next = initiatedRecoveryIds.includes(ticketId)
      ? initiatedRecoveryIds.filter((id) => id !== ticketId)
      : [...initiatedRecoveryIds, ticketId];
    setInitiatedRecoveryIds(next);
    localStorage.setItem('initiated_recovery_tickets', JSON.stringify(next));
  };

  if (loading && !data) {
    return (
      <div className="p-8 space-y-6">
        <ChartSkeleton />
      </div>
    );
  }

  if (errorMsg && !data) {
    return (
      <div className="p-8 max-w-xl mx-auto mt-12">
        <ErrorAlert message={errorMsg} onRetry={() => fetchForecast()} />
      </div>
    );
  }

  const pq = data?.projected_quarters_inr || { Q1: 0, Q2: 0, Q3: 0, Q4: 0 };
  const baseProjectedTotal =
    quarterFilter === 'ALL'
      ? targetYear === currentYear
        ? ['Q1', 'Q2', 'Q3', 'Q4']
            .filter((_, idx) => idx + 1 >= currentQuarter)
            .reduce((acc, k) => acc + (pq[k] || 0), 0)
        : data?.projected_annual_gross_inr || 0
      : pq[quarterFilter] || 0;

  // Scale by selected future date window within the quarter/year
  const minDateBound = targetYear === currentYear ? todayIso : `${targetYear}-01-01`;
  const maxDateBound = `${targetYear}-12-31`;
  let dateScale = 1.0;
  if (fromDate && toDate && toDate >= fromDate) {
    const d1 = new Date(fromDate);
    const d2 = new Date(toDate);
    const selectedDays = Math.floor((d2 - d1) / (1000 * 60 * 60 * 24)) + 1;
    const expectedFullDays =
      quarterFilter === 'ALL'
        ? targetYear === currentYear
          ? Math.max(1, Math.floor((new Date(maxDateBound) - new Date(minDateBound)) / (1000 * 60 * 60 * 24)) + 1)
          : 365
        : 91;
    dateScale = Math.min(1.0, Math.max(0.05, selectedDays / expectedFullDays));
  }

  const selectedProjectedTotal = Math.round(baseProjectedTotal * dateScale);
  const grossAnnual = data?.projected_annual_gross_inr || 1;
  const netRatio = (data?.projected_annual_net_inr || grossAnnual) / grossAnnual;
  const selectedNetTotal = Math.round(selectedProjectedTotal * netRatio);

  const reclaimableInr = Math.round(((data?.cancelled_recovery?.recoverable_credit_inr || 0) * reclaimPct) / 100);
  const bookingSavingsInr = Math.round(data?.advance_booking?.estimated_savings_inr || 0);
  const totalActionableImpact = reclaimableInr + bookingSavingsInr;

  const chartQuarters =
    quarterFilter === 'ALL'
      ? targetYear === currentYear
        ? [1, 2, 3, 4].filter((q) => q >= currentQuarter).map((q) => `Q${q}`)
        : ['Q1', 'Q2', 'Q3', 'Q4']
      : [quarterFilter];

  return (
    <div className="p-6 space-y-6">
      {/* Top Future-Only Controls */}
      <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">Predictive Future Travel Spend Forecasting</h3>
            <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-emerald-100 dark:bg-emerald-900/50 text-emerald-700 dark:text-emerald-300">
              Future-Only Model
            </span>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Studies active historical data (learned +{data?.learned_qoq_growth_pct ?? 12}% QoQ slope &amp; seasonal weights) to forecast any future year &amp; quarter
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          {/* Future Year Selector */}
          <div className="flex items-center gap-1.5 bg-slate-100 dark:bg-slate-700 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-600">
            <Calendar className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span className="font-semibold text-slate-600 dark:text-slate-300">Forecast Year:</span>
            <select
              value={targetYear}
              onChange={(e) => setTargetYear(parseInt(e.target.value, 10))}
              className="bg-slate-100 dark:bg-slate-700 text-slate-900 dark:text-white font-bold focus:outline-none cursor-pointer"
            >
              {futureYears.map((yr) => (
                <option key={yr} value={yr} className="bg-white dark:bg-slate-800 text-slate-900 dark:text-white">
                  {yr} {yr === currentYear ? '(Current)' : '(Future)'}
                </option>
              ))}
            </select>
          </div>

          {/* Future Quarter Selector */}
          <div className="flex items-center gap-1.5 bg-slate-100 dark:bg-slate-700 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-600">
            <Filter className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
            <select
              value={quarterFilter}
              onChange={(e) => setQuarterFilter(e.target.value)}
              className="bg-slate-100 dark:bg-slate-700 text-slate-900 dark:text-white font-bold focus:outline-none cursor-pointer"
            >
              {availableQuarters.map((opt) => (
                <option key={opt.value} value={opt.value} className="bg-white dark:bg-slate-800 text-slate-900 dark:text-white">
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {/* Future-Only Date Range Picker (prevents previous years / past dates) */}
          <div className="flex items-center gap-2 bg-slate-100 dark:bg-slate-700 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-600">
            <Calendar className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <input
              type="date"
              min={minDateBound}
              max={maxDateBound}
              value={fromDate}
              onChange={(e) => {
                const v = e.target.value;
                if (v && v >= minDateBound) setFromDate(v);
              }}
              className="bg-slate-100 dark:bg-slate-700 text-slate-900 dark:text-white font-bold focus:outline-none cursor-pointer"
            />
            <span className="text-slate-400">to</span>
            <input
              type="date"
              min={fromDate || minDateBound}
              max={maxDateBound}
              value={toDate}
              onChange={(e) => {
                const v = e.target.value;
                if (v && v >= (fromDate || minDateBound)) setToDate(v);
              }}
              className="bg-slate-100 dark:bg-slate-700 text-slate-900 dark:text-white font-bold focus:outline-none cursor-pointer"
            />
          </div>
        </div>
      </div>

      {actionBanner && (
        <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-xs font-semibold flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{actionBanner}</span>
        </div>
      )}

      {/* 4 Future Forecast & Actionable Savings KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
          <p className="text-xs font-semibold text-slate-500 uppercase">Historical Baseline ({currentYear})</p>
          <h3 className="text-2xl font-black text-slate-900 dark:text-white mt-1">₹{Math.round(data?.historical_total_inr || 0).toLocaleString('en-IN')}</h3>
          <p className="text-xs text-slate-400 mt-0.5">Learned Trend: +{data?.learned_qoq_growth_pct ?? 12}% QoQ</p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
          <p className="text-xs font-semibold text-blue-600 dark:text-blue-400 uppercase">
            {quarterFilter === 'ALL' ? `${targetYear} Gross Forecast` : `${quarterFilter} ${targetYear} Forecast`}
          </p>
          <h3 className="text-2xl font-black text-blue-600 dark:text-blue-400 mt-1">₹{Math.round(selectedProjectedTotal).toLocaleString('en-IN')}</h3>
          <p className="text-xs text-slate-400 mt-0.5">Unmitigated baseline trajectory</p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
          <p className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 uppercase">
            Net Forecast (After {policyShiftPct}% Shift)
          </p>
          <h3 className="text-2xl font-black text-indigo-600 dark:text-indigo-400 mt-1">₹{selectedNetTotal.toLocaleString('en-IN')}</h3>
          <p className="text-xs text-emerald-600 dark:text-emerald-400 font-semibold mt-0.5">
            Saves ₹{Math.round(selectedProjectedTotal - selectedNetTotal).toLocaleString('en-IN')} in {targetYear}
          </p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-emerald-200 dark:border-emerald-800 shadow-sm">
          <p className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 uppercase">Total Actionable Cash Impact</p>
          <h3 className="text-2xl font-black text-emerald-600 dark:text-emerald-400 mt-1">₹{totalActionableImpact.toLocaleString('en-IN')}</h3>
          <p className="text-xs text-slate-400 mt-0.5">Airline Credits + Advance Booking</p>
        </div>
      </div>

      {/* Multi-Quarter Future Chart */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h4 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-blue-600" />
              <span>Projected Travel Spend by Business Unit ({targetYear} • {quarterFilter})</span>
            </h4>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Quarterly projections computed from your live dataset's Business Unit share &amp; seasonal weights (Q1: {data?.seasonal_weights_pct?.Q1}%, Q2: {data?.seasonal_weights_pct?.Q2}%, Q3: {data?.seasonal_weights_pct?.Q3}%, Q4: {data?.seasonal_weights_pct?.Q4}%)
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5 text-xs font-mono">
            {chartQuarters.map((q) => (
              <span key={q} className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-200 font-bold">
                {q} {targetYear}: ₹{Math.round((pq[q] || 0) * dateScale).toLocaleString('en-IN')}
              </span>
            ))}
          </div>
        </div>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={(data?.by_business_unit || []).map((b) => ({
                ...b,
                q1_projected_inr: Math.round((b.q1_projected_inr || 0) * dateScale),
                q2_projected_inr: Math.round((b.q2_projected_inr || 0) * dateScale),
                q3_projected_inr: Math.round((b.q3_projected_inr || 0) * dateScale),
                q4_projected_inr: Math.round((b.q4_projected_inr || 0) * dateScale),
              }))}
            >
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
              <XAxis dataKey="business_unit" stroke={textColor} fontSize={12} />
              <YAxis stroke={textColor} fontSize={12} tickFormatter={(v) => `₹${Math.round(v / 1000)}k`} />
              <Tooltip
                formatter={(val) => `₹${Math.round(val).toLocaleString('en-IN')}`}
                contentStyle={{ backgroundColor: isDark ? '#1e293b' : '#ffffff', borderColor: gridColor, borderRadius: '8px' }}
              />
              <Legend layout="horizontal" verticalAlign="top" align="right" wrapperStyle={{ fontSize: '11px' }} />
              {chartQuarters.includes('Q1') && <Bar dataKey="q1_projected_inr" name={`Q1 ${targetYear}`} fill="#06b6d4" radius={[4, 4, 0, 0]} />}
              {chartQuarters.includes('Q2') && <Bar dataKey="q2_projected_inr" name={`Q2 ${targetYear}`} fill="#10b981" radius={[4, 4, 0, 0]} />}
              {chartQuarters.includes('Q3') && <Bar dataKey="q3_projected_inr" name={`Q3 ${targetYear}`} fill="#2563eb" radius={[4, 4, 0, 0]} />}
              {chartQuarters.includes('Q4') && <Bar dataKey="q4_projected_inr" name={`Q4 ${targetYear}`} fill="#4f46e5" radius={[4, 4, 0, 0]} />}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Actionable CFO Workbenches: Cancelled Credit Recovery + Advance Booking Policy Simulator */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Workbench 1: Cancelled Ticket Refund & Credit Recovery */}
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
            <div>
              <h4 className="text-sm font-bold text-slate-900 dark:text-white">Cancelled Ticket Refund &amp; Credit Recovery</h4>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                Actionable recovery queue for unused / cancelled legs (travelled_flag = 'N')
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => handleExportCsv(`/api/forecasting/cancelled-credits.csv?reclaim_pct=${reclaimPct}`, 'Cancelled_Ticket_Refund_Recovery.csv')}
                className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs flex items-center gap-1.5 cursor-pointer"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Export Credits CSV</span>
              </button>
            </div>
          </div>

          {/* Interactive Reclaim Rate Slider */}
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-4 text-xs">
            <div className="flex items-center gap-2">
              <Sliders className="w-4 h-4 text-emerald-600" />
              <span className="font-semibold text-slate-700 dark:text-slate-300">Airline Reclaim Rate: <strong className="text-emerald-600">{reclaimPct}%</strong></span>
            </div>
            <input
              type="range"
              min="50"
              max="100"
              step="5"
              value={reclaimPct}
              onChange={(e) => setReclaimPct(parseInt(e.target.value, 10))}
              className="w-36 accent-emerald-600 cursor-pointer"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-700/40 border border-slate-200 dark:border-slate-600">
              <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase">
                Total Cancelled ({data?.cancelled_recovery?.cancelled_legs ?? 0} Legs)
              </p>
              <p className="text-xl font-black text-slate-900 dark:text-white mt-1">
                ₹{Math.round(data?.cancelled_recovery?.recoverable_credit_inr ?? 0).toLocaleString('en-IN')}
              </p>
            </div>
            <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800">
              <p className="text-[11px] font-semibold text-emerald-700 dark:text-emerald-300 uppercase">
                Reclaimable ({reclaimPct}%)
              </p>
              <p className="text-xl font-black text-emerald-700 dark:text-emerald-300 mt-1">
                ₹{reclaimableInr.toLocaleString('en-IN')}
              </p>
            </div>
          </div>

          <div className="space-y-1.5">
            <p className="text-[11px] font-bold text-slate-500 dark:text-slate-400 uppercase">Top Divisions Holding Unused Credits</p>
            {(data?.cancelled_recovery?.by_business_unit || []).map((bu, idx) => (
              <div key={idx} className="flex items-center justify-between text-xs py-1 border-b border-slate-100 dark:border-slate-700/50 last:border-0">
                <span className="font-semibold text-slate-700 dark:text-slate-200">{bu.business_unit}</span>
                <span className="font-mono font-bold text-amber-600 dark:text-amber-400">₹{Math.round(bu.recoverable_credit_inr).toLocaleString('en-IN')}</span>
              </div>
            ))}
          </div>

          <button
            type="button"
            onClick={() => setShowCancelledTickets((s) => !s)}
            className="w-full py-2 rounded-xl bg-slate-100 dark:bg-slate-700/60 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-bold text-slate-700 dark:text-slate-200 flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <Eye className="w-3.5 h-3.5" />
            <span>{showCancelledTickets ? 'Hide' : 'Review & Initiate'} Top Claimable Tickets ({initiatedRecoveryIds.length} Initiated)</span>
            {showCancelledTickets ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>

          {showCancelledTickets && (
            <div className="overflow-x-auto max-h-60 border border-slate-200 dark:border-slate-700 rounded-xl">
              <table className="w-full text-left text-[11px]">
                <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 uppercase">
                  <tr>
                    <th className="p-2">Ticket</th>
                    <th className="p-2">Employee &amp; Route</th>
                    <th className="p-2 text-right">Value</th>
                    <th className="p-2 text-center">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-700">
                  {(data?.cancelled_recovery?.top_tickets || []).map((t) => {
                    const done = initiatedRecoveryIds.includes(t.ticket_id);
                    return (
                      <tr key={t.ticket_id}>
                        <td className="p-2 font-mono font-bold text-blue-600 dark:text-blue-400">{t.ticket_id}</td>
                        <td className="p-2">
                          <div className="font-semibold text-slate-800 dark:text-slate-200">{t.employee_name}</div>
                          <div className="text-[10px] text-slate-500">{t.route} • {t.booking_channel}</div>
                        </td>
                        <td className="p-2 text-right font-mono font-bold">₹{Math.round(t.amount_inr).toLocaleString('en-IN')}</td>
                        <td className="p-2 text-center">
                          <button
                            type="button"
                            onClick={() => toggleRecoveryClaim(t.ticket_id)}
                            className={`px-2 py-1 rounded text-[10px] font-bold cursor-pointer ${
                              done
                                ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-300'
                                : 'bg-amber-100 text-amber-800 hover:bg-amber-200 dark:bg-amber-900/50 dark:text-amber-300'
                            }`}
                          >
                            {done ? 'Claim Initiated ✓' : 'Initiate Claim'}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Workbench 2: Advance Booking Leakage & Policy Simulator */}
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
            <div>
              <h4 className="text-sm font-bold text-slate-900 dark:text-white">Advance Booking Leakage &amp; Savings Engine</h4>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                Simulate advance-purchase policy targets &amp; export &lt;7d bookings for manager review
              </p>
            </div>
            <button
              type="button"
              onClick={() => handleExportCsv('/api/forecasting/last-minute.csv', 'Last_Minute_Booking_Leakage.csv')}
              className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs flex items-center gap-1.5 cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Export &lt;7d CSV</span>
            </button>
          </div>

          {/* Interactive Policy Shift Slider (Directly Updates Future Forecast!) */}
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-4 text-xs">
            <div className="flex items-center gap-2">
              <Sliders className="w-4 h-4 text-blue-600" />
              <span className="font-semibold text-slate-700 dark:text-slate-300">
                Policy Shift Target: <strong className="text-blue-600">{policyShiftPct}%</strong> <span className="text-[10px] text-slate-400">(Avg Lead: {data?.advance_booking?.avg_lead_days ?? 0}d)</span>
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="50"
              step="5"
              value={policyShiftPct}
              onChange={(e) => setPolicyShiftPct(parseInt(e.target.value, 10))}
              className="w-36 accent-blue-600 cursor-pointer"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800">
              <p className="text-[11px] font-semibold text-rose-700 dark:text-rose-300 uppercase">Last-Minute (&lt;7 Days)</p>
              <p className="text-xl font-black text-rose-700 dark:text-rose-300 mt-1">
                ₹{Math.round(data?.advance_booking?.last_minute_spend_inr ?? 0).toLocaleString('en-IN')}
              </p>
              <p className="text-[11px] text-rose-600 dark:text-rose-400 mt-0.5">
                {data?.advance_booking?.last_minute_count ?? 0} legs ({data?.advance_booking?.last_minute_pct ?? 0}%)
              </p>
            </div>
            <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800">
              <p className="text-[11px] font-semibold text-emerald-700 dark:text-emerald-300 uppercase">
                Projected Savings ({policyShiftPct}% Shift)
              </p>
              <p className="text-xl font-black text-emerald-700 dark:text-emerald-300 mt-1">
                ₹{bookingSavingsInr.toLocaleString('en-IN')}
              </p>
              <p className="text-[11px] text-emerald-600 dark:text-emerald-400 mt-0.5">Applied directly to {targetYear} Net Forecast</p>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2 text-center text-xs">
            <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-700/40">
              <p className="text-[10px] text-slate-500 dark:text-slate-400 uppercase font-semibold">&lt;7 Days</p>
              <p className="font-black text-slate-900 dark:text-white mt-0.5">{data?.advance_booking?.last_minute_count ?? 0} legs</p>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-700/40">
              <p className="text-[10px] text-slate-500 dark:text-slate-400 uppercase font-semibold">7–20 Days</p>
              <p className="font-black text-slate-900 dark:text-white mt-0.5">{data?.advance_booking?.standard_count ?? 0} legs</p>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-700/40">
              <p className="text-[10px] text-slate-500 dark:text-slate-400 uppercase font-semibold">21+ Days</p>
              <p className="font-black text-slate-900 dark:text-white mt-0.5">{data?.advance_booking?.early_saver_count ?? 0} legs</p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setShowLastMinuteTickets((s) => !s)}
            className="w-full py-2 rounded-xl bg-slate-100 dark:bg-slate-700/60 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-bold text-slate-700 dark:text-slate-200 flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <Eye className="w-3.5 h-3.5" />
            <span>{showLastMinuteTickets ? 'Hide' : 'Inspect'} Top Last-Minute Bookings (&lt;7 Days)</span>
            {showLastMinuteTickets ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>

          {showLastMinuteTickets && (
            <div className="overflow-x-auto max-h-60 border border-slate-200 dark:border-slate-700 rounded-xl">
              <table className="w-full text-left text-[11px]">
                <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 uppercase">
                  <tr>
                    <th className="p-2">Ticket</th>
                    <th className="p-2">Employee &amp; Route</th>
                    <th className="p-2 text-center">Lead</th>
                    <th className="p-2 text-right">Spend</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-700">
                  {(data?.advance_booking?.top_last_minute || []).map((t) => (
                    <tr key={t.ticket_id}>
                      <td className="p-2 font-mono font-bold text-blue-600 dark:text-blue-400">{t.ticket_id}</td>
                      <td className="p-2">
                        <div className="font-semibold text-slate-800 dark:text-slate-200">{t.employee_name}</div>
                        <div className="text-[10px] text-slate-500">{t.route} ({t.cabin_class})</div>
                      </td>
                      <td className="p-2 text-center">
                        <span className="px-1.5 py-0.5 rounded bg-rose-100 dark:bg-rose-900/50 text-rose-700 dark:text-rose-300 font-bold">
                          {t.lead_days}d
                        </span>
                      </td>
                      <td className="p-2 text-right font-mono font-bold">₹{Math.round(t.amount_inr).toLocaleString('en-IN')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
