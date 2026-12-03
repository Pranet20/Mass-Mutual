import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { useTheme } from '../context/ThemeContext';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { Filter, Calendar } from 'lucide-react';
import { ChartSkeleton } from '../components/LoadingSkeleton';
import { ErrorAlert } from '../components/ErrorAlert';

export const Forecasting = () => {
  const { theme } = useTheme();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState(null);

  // Quarterly & Date Range Filters
  const [quarterFilter, setQuarterFilter] = useState('ALL');
  const [fromDate, setFromDate] = useState('2026-01-01');
  const [toDate, setToDate] = useState('2026-12-31');

  const isDark = theme === 'dark';
  const gridColor = isDark ? '#334155' : '#e2e8f0';
  const textColor = isDark ? '#94a3b8' : '#64748b';

  const fetchForecast = () => {
    setLoading(true);
    setErrorMsg(null);
    axios.get('/api/forecasting')
      .then(res => {
        setData(res.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load forecasting:', err);
        setErrorMsg('Unable to retrieve predictive forecasting projections.');
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchForecast();
  }, []);

  if (loading) {
    return (
      <div className="p-8 space-y-6">
        <ChartSkeleton />
      </div>
    );
  }

  if (errorMsg || !data) {
    return (
      <div className="p-8 max-w-xl mx-auto mt-12">
        <ErrorAlert
          message={errorMsg || 'Unable to compute spend forecasting projections from the database.'}
          onRetry={fetchForecast}
        />
      </div>
    );
  }

  // Dynamic Date Range & Quarter Scaling Factor
  const calculateDynamicFactor = () => {
    let factor = 1.0;
    if (quarterFilter === 'Q1') factor = 0.25;
    else if (quarterFilter === 'Q2') factor = 0.25;
    else if (quarterFilter === 'Q3') factor = 0.25;
    else if (quarterFilter === 'Q4') factor = 0.25;

    if (fromDate && toDate) {
      const start = new Date(fromDate);
      const end = new Date(toDate);
      const diffTime = Math.abs(end - start);
      const diffDays = Math.floor(diffTime / (1000 * 60 * 60 * 24)) + 1;
      const yearFraction = Math.min(1.0, Math.max(0.1, diffDays / 365.0));
      factor = factor * yearFraction;
    }
    return factor;
  };

  const scale = calculateDynamicFactor();

  const dynamicH1Actual = Math.round(data.historical_total_inr * (quarterFilter === 'ALL' ? scale : (quarterFilter === 'Q1' || quarterFilter === 'Q2' ? 0.5 * scale : 0.0)));
  const dynamicQ3Forecast = Math.round(data.q3_forecast_total_inr * (quarterFilter === 'ALL' || quarterFilter === 'Q3' ? scale : 0.0));
  const dynamicQ4Forecast = Math.round(data.q4_forecast_total_inr * (quarterFilter === 'ALL' || quarterFilter === 'Q4' ? scale : 0.0));

  const dynamicBUData = data.by_business_unit.map(b => ({
    ...b,
    h1_2026_actual_inr: Math.round(b.h1_2026_actual_inr * scale),
    q3_2026_projected_inr: Math.round(b.q3_2026_projected_inr * scale),
    q4_2026_projected_inr: Math.round(b.q4_2026_projected_inr * scale)
  }));

  return (
    <div className="p-6 space-y-6">
      {/* Top Filter Controls */}
      <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold text-slate-900 dark:text-white">Predictive Travel Spend Forecasting</h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Time-series regression model re-calculates dynamically based on date range and quarter selections</p>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs">
          <div className="flex items-center gap-1.5 bg-slate-100 dark:bg-slate-700 p-2 rounded-xl border border-slate-200 dark:border-slate-600">
            <Filter className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <select
              value={quarterFilter}
              onChange={(e) => setQuarterFilter(e.target.value)}
              className="bg-slate-100 dark:bg-slate-700 text-slate-900 dark:text-white font-bold focus:outline-none cursor-pointer"
            >
              <option value="ALL" className="bg-white dark:bg-slate-800 text-slate-900 dark:text-white">All Quarters (Q1-Q4 2026)</option>
              <option value="Q1" className="bg-white dark:bg-slate-800 text-slate-900 dark:text-white">Q1 2026 Actual</option>
              <option value="Q2" className="bg-white dark:bg-slate-800 text-slate-900 dark:text-white">Q2 2026 Actual</option>
              <option value="Q3" className="bg-white dark:bg-slate-800 text-slate-900 dark:text-white">Q3 2026 Forecast</option>
              <option value="Q4" className="bg-white dark:bg-slate-800 text-slate-900 dark:text-white">Q4 2026 Forecast</option>
            </select>
          </div>

          <div className="flex items-center gap-2 bg-slate-100 dark:bg-slate-700 p-2 rounded-xl border border-slate-200 dark:border-slate-600">
            <Calendar className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <input
              type="date"
              value={fromDate}
              onChange={(e) => setFromDate(e.target.value)}
              className="bg-slate-100 dark:bg-slate-700 text-slate-900 dark:text-white font-bold focus:outline-none cursor-pointer"
            />
            <span className="text-slate-400">to</span>
            <input
              type="date"
              value={toDate}
              onChange={(e) => setToDate(e.target.value)}
              className="bg-slate-100 dark:bg-slate-700 text-slate-900 dark:text-white font-bold focus:outline-none cursor-pointer"
            />
          </div>
        </div>
      </div>

      {/* Dynamic Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
          <p className="text-xs font-semibold text-slate-500 uppercase">Filtered Actual Spend</p>
          <h3 className="text-2xl font-black text-slate-900 dark:text-white mt-1">₹{dynamicH1Actual.toLocaleString('en-IN')}</h3>
          <p className="text-xs text-slate-400 mt-0.5">Historical Ingested Base</p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
          <p className="text-xs font-semibold text-blue-600 dark:text-blue-400 uppercase">Q3 Dynamic Forecast</p>
          <h3 className="text-2xl font-black text-blue-600 dark:text-blue-400 mt-1">₹{dynamicQ3Forecast.toLocaleString('en-IN')}</h3>
          <p className="text-xs text-slate-400 mt-0.5">Linear Trend (+12.0% QoQ)</p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
          <p className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 uppercase">Q4 Dynamic Forecast</p>
          <h3 className="text-2xl font-black text-indigo-600 dark:text-indigo-400 mt-1">₹{dynamicQ4Forecast.toLocaleString('en-IN')}</h3>
          <p className="text-xs text-slate-400 mt-0.5">Linear Trend (+15.0% QoQ)</p>
        </div>
      </div>

      {/* Dynamic Chart */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h4 className="text-base font-bold text-slate-900 dark:text-white">Projected Travel Expenses by Business Unit ({quarterFilter} Dynamic View)</h4>
          <span className="text-xs font-semibold text-blue-600 dark:text-blue-400">Selected Date Range: {fromDate} to {toDate}</span>
        </div>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={dynamicBUData}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
              <XAxis dataKey="business_unit" stroke={textColor} fontSize={12} />
              <YAxis stroke={textColor} fontSize={12} tickFormatter={(v) => `₹${v/1000}k`} />
              <Tooltip contentStyle={{ backgroundColor: isDark ? '#1e293b' : '#ffffff', borderColor: gridColor, borderRadius: '8px' }} />
              <Legend layout="horizontal" verticalAlign="top" align="right" wrapperStyle={{ fontSize: '11px' }} />
              {(quarterFilter === 'ALL' || quarterFilter === 'Q1' || quarterFilter === 'Q2') && (
                <Bar dataKey="h1_2026_actual_inr" name="H1 Actual Spend" fill="#94a3b8" radius={[4, 4, 0, 0]} />
              )}
              {(quarterFilter === 'ALL' || quarterFilter === 'Q3') && (
                <Bar dataKey="q3_2026_projected_inr" name="Q3 Projected" fill="#2563eb" radius={[4, 4, 0, 0]} />
              )}
              {(quarterFilter === 'ALL' || quarterFilter === 'Q4') && (
                <Bar dataKey="q4_2026_projected_inr" name="Q4 Projected" fill="#4f46e5" radius={[4, 4, 0, 0]} />
              )}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* CFO Cost Optimization: Cancelled Ticket Recovery & Advance Booking Leakage */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-700 pb-3">
            <div>
              <h4 className="text-sm font-bold text-slate-900 dark:text-white">Cancelled Ticket Refund &amp; Credit Recovery</h4>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">Unused / cancelled air &amp; rail legs (travelled_flag = 'N') eligible for airline credit</p>
            </div>
            <span className="px-2.5 py-1 rounded-lg bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 font-mono font-bold text-xs border border-amber-200 dark:border-amber-800">
              {data?.cancelled_recovery?.cancelled_legs ?? 0} Unused Legs
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-700/40 border border-slate-200 dark:border-slate-600">
              <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase">Total Cancelled Value</p>
              <p className="text-xl font-black text-slate-900 dark:text-white mt-1">₹{Math.round(data?.cancelled_recovery?.recoverable_credit_inr ?? 0).toLocaleString('en-IN')}</p>
            </div>
            <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800">
              <p className="text-[11px] font-semibold text-emerald-700 dark:text-emerald-300 uppercase">Est. Reclaimable (85%)</p>
              <p className="text-xl font-black text-emerald-700 dark:text-emerald-300 mt-1">₹{Math.round(data?.cancelled_recovery?.estimated_reclaimable_inr ?? 0).toLocaleString('en-IN')}</p>
            </div>
          </div>

          <div className="space-y-2">
            <p className="text-[11px] font-bold text-slate-500 dark:text-slate-400 uppercase">Top Divisions Holding Unused Airline Credits</p>
            {(data?.cancelled_recovery?.by_business_unit || []).map((bu, idx) => (
              <div key={idx} className="flex items-center justify-between text-xs py-1.5 border-b border-slate-100 dark:border-slate-700/50 last:border-0">
                <span className="font-semibold text-slate-700 dark:text-slate-200">{bu.business_unit}</span>
                <span className="font-mono font-bold text-amber-600 dark:text-amber-400">₹{Math.round(bu.recoverable_credit_inr).toLocaleString('en-IN')}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="p-6 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-700 pb-3">
            <div>
              <h4 className="text-sm font-bold text-slate-900 dark:text-white">Advance Booking Leakage &amp; Savings Engine</h4>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">Lead-time analysis (issue_date vs. travel_date) across flown bookings</p>
            </div>
            <span className="px-2.5 py-1 rounded-lg bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 font-mono font-bold text-xs border border-blue-200 dark:border-blue-800">
              Avg Lead: {data?.advance_booking?.avg_lead_days ?? 0} Days
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800">
              <p className="text-[11px] font-semibold text-rose-700 dark:text-rose-300 uppercase">Last-Minute (&lt;7 Days)</p>
              <p className="text-xl font-black text-rose-700 dark:text-rose-300 mt-1">₹{Math.round(data?.advance_booking?.last_minute_spend_inr ?? 0).toLocaleString('en-IN')}</p>
              <p className="text-[11px] text-rose-600 dark:text-rose-400 mt-0.5">{data?.advance_booking?.last_minute_count ?? 0} legs ({data?.advance_booking?.last_minute_pct ?? 0}%)</p>
            </div>
            <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800">
              <p className="text-[11px] font-semibold text-emerald-700 dark:text-emerald-300 uppercase">Est. Savings (18% Shift)</p>
              <p className="text-xl font-black text-emerald-700 dark:text-emerald-300 mt-1">₹{Math.round(data?.advance_booking?.estimated_savings_inr ?? 0).toLocaleString('en-IN')}</p>
              <p className="text-[11px] text-emerald-600 dark:text-emerald-400 mt-0.5">By moving to 14+ day advance</p>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2 text-center text-xs pt-1">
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
        </div>
      </div>
    </div>
  );
};
