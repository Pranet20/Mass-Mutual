import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { Search, UserPlus, Trash2, Eye, Upload, CheckCircle2, AlertCircle, FileSpreadsheet, FileText, User, ShieldAlert, Filter, Layers, Users, MapPin, Download } from 'lucide-react';
import { EmployeeDetailModal } from '../components/EmployeeDetailModal';
import { TableSkeleton } from '../components/LoadingSkeleton';
import { ErrorAlert } from '../components/ErrorAlert';

export const Employees = () => {
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState(null);
  const [search, setSearch] = useState('');
  const [filterType, setFilterType] = useState('ALL'); // 'ALL', 'ALLOCATED', 'NULL'
  const [selectedEmpId, setSelectedEmpId] = useState(null);
  
  // Modal State
  const [showAddModal, setShowAddModal] = useState(false);
  const [modalTab, setModalTab] = useState('csv'); // 'single' or 'csv'
  const [notificationMsg, setNotificationMsg] = useState('');

  // Single Employee Form State
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [bu, setBu] = useState('Global Technology');
  const [dept, setDept] = useState('Software Engineering');
  const [designation, setDesignation] = useState('Senior Engineer');
  const [location, setLocation] = useState('Bengaluru');

  // CSV Upload State
  const [csvFile, setCsvFile] = useState(null);
  const [importError, setImportError] = useState('');
  const [uploading, setUploading] = useState(false);

  const fetchEmployees = () => {
    setLoading(true);
    setFetchError(null);
    axios.get('/api/employees')
      .then(res => {
        setEmployees(res.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load employees:', err);
        setFetchError('Unable to load employee directory from database.');
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchEmployees();
  }, []);

  const handleAddEmployee = (e) => {
    e.preventDefault();
    axios.post('/api/employees', {
      employee_name: name,
      email: email,
      business_unit: bu,
      department: dept,
      designation: designation,
      location: location
    })
    .then(res => {
      setNotificationMsg(res.data.message || 'Employee created successfully!');
      setShowAddModal(false);
      setName('');
      setEmail('');
      fetchEmployees();
    });
  };

  const handleCSVUpload = (e) => {
    e.preventDefault();
    if (!csvFile) return;

    const formData = new FormData();
    formData.append('file', csvFile);

    setImportError('');
    setUploading(true);
    axios.post('/api/employees/upload-csv', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    .then(res => {
      setNotificationMsg(res.data.message);
      setUploading(false);
      setShowAddModal(false);
      setCsvFile(null);
      fetchEmployees();
    })
    .catch(err => {
      setImportError(err.response?.data?.message || 'Failed to process CSV file.');
      setUploading(false);
    });
  };

  const handleDeleteEmployee = (id) => {
    if (window.confirm(`Delete employee ${id}?`)) {
      axios.delete(`/api/employees/${id}`)
        .then(() => fetchEmployees());
    }
  };

  const [page, setPage] = useState(1);
  const pageSize = 25;
  useEffect(() => setPage(1), [search, filterType]);

  const filteredEmployees = employees.filter(e => {
    const matchesSearch =
      e.employee_name.toLowerCase().includes(search.toLowerCase()) ||
      e.employee_id.toLowerCase().includes(search.toLowerCase()) ||
      e.business_unit.toLowerCase().includes(search.toLowerCase()) ||
      e.department.toLowerCase().includes(search.toLowerCase()) ||
      (e.current_location || '').toLowerCase().includes(search.toLowerCase()) ||
      (e.current_hotel || '').toLowerCase().includes(search.toLowerCase()) ||
      (e.live_status || '').toLowerCase().includes(search.toLowerCase());
    
    if (!matchesSearch) return false;
    if (filterType === 'ALLOCATED') return !e.is_allowance_null;
    if (filterType === 'NULL') return e.is_allowance_null;
    if (filterType === 'DUTY_OF_CARE') return e.live_status === 'On Trip' || e.live_status === 'Upcoming Trip' || e.flown_trips > 0;
    return true;
  });
  const pages = Math.max(1, Math.ceil(filteredEmployees.length / pageSize));
  const current = Math.min(page, pages);
  const visibleEmployees = filteredEmployees.slice((current - 1) * pageSize, current * pageSize);

  const nullCount = employees.filter(e => e.is_allowance_null).length;
  const allocatedCount = employees.filter(e => !e.is_allowance_null).length;
  const dutyCount = employees.filter(e => e.live_status === 'On Trip' || e.live_status === 'Upcoming Trip' || e.flown_trips > 0).length;

  return (
    <div className="p-6 space-y-6">
      {/* Top Banner & Action Controls */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">Corporate Employee Directory & Management</h2>
          <p className="text-xs text-slate-500 mt-0.5">Manage Verified Corporate Employees, Income Allowances & Governed Data Quality Rules</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={async () => {
              try {
                const res = await axios.get('/api/employees/duty-of-care.csv', { responseType: 'blob' });
                const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }));
                const a = document.createElement('a');
                a.href = url;
                a.download = 'Duty_of_Care_Traveler_Roster.csv';
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
              } catch {
                alert('Failed to export Duty of Care roster.');
              }
            }}
            className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs shadow-sm flex items-center gap-1.5 cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Duty of Care CSV</span>
          </button>

          <button
            type="button"
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold text-xs shadow-sm flex items-center gap-2 cursor-pointer"
          >
            <UserPlus className="w-4 h-4" />
            <span>Import CSV</span>
          </button>
        </div>
      </div>

      {/* KPI Overview Summary Bar */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-4 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase">Total Corporate Headcount</p>
            <h3 className="text-xl font-black text-slate-900 dark:text-white mt-0.5">{employees.length} Employees</h3>
            <p className="text-[11px] text-slate-500 mt-0.5">Active Master Records</p>
          </div>
          <div className="w-10 h-10 rounded-xl bg-blue-50 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400 flex items-center justify-center font-bold">
            <Users className="w-5 h-5" />
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase">Standard Allocated Budget</p>
            <h3 className="text-xl font-black text-emerald-600 dark:text-emerald-400 mt-0.5">{allocatedCount} Profiles</h3>
            <p className="text-[11px] text-emerald-600 mt-0.5">100% Validated Allowances</p>
          </div>
          <div className="w-10 h-10 rounded-xl bg-emerald-50 dark:bg-emerald-900/40 text-emerald-600 dark:text-emerald-400 flex items-center justify-center font-bold">
            <CheckCircle2 className="w-5 h-5" />
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase">Unallocated / Null Records</p>
            <h3 className="text-xl font-black text-amber-500 dark:text-amber-400 mt-0.5">{nullCount} Records</h3>
            <p className="text-[11px] text-amber-600 dark:text-amber-400 mt-0.5">Graceful Null-Safety Handled</p>
          </div>
          <div className="w-10 h-10 rounded-xl bg-amber-50 dark:bg-amber-900/40 text-amber-500 dark:text-amber-400 flex items-center justify-center font-bold">
            <ShieldAlert className="w-5 h-5" />
          </div>
        </div>
      </div>

      {/* Action Notification Banner */}
      {notificationMsg && (
        <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200 text-xs font-semibold flex items-center justify-between shadow-sm">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>{notificationMsg}</span>
          </div>
          <button type="button" onClick={() => setNotificationMsg('')} className="text-xs font-bold text-emerald-600 hover:underline">Dismiss</button>
        </div>
      )}

      {/* Filter and Search Bar Controls */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
        {/* Search Input */}
        <div className="relative flex-1 w-full">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search by Employee Name, ID, Business Unit, or Department..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs focus:outline-none"
          />
        </div>

        {/* Filter Slicer Toggle */}
        <div className="flex flex-wrap items-center gap-1.5 bg-slate-100 dark:bg-slate-800 p-1 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setFilterType('ALL')}
            className={`px-3 py-1.5 rounded-lg transition-all ${
              filterType === 'ALL'
                ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-400 shadow-sm font-bold'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            All Employees ({employees.length})
          </button>

          <button
            type="button"
            onClick={() => setFilterType('ALLOCATED')}
            className={`px-3 py-1.5 rounded-lg transition-all ${
              filterType === 'ALLOCATED'
                ? 'bg-white dark:bg-slate-700 text-emerald-600 dark:text-emerald-400 shadow-sm font-bold'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            Allocated ({allocatedCount})
          </button>

          <button
            type="button"
            onClick={() => setFilterType('NULL')}
            className={`px-3 py-1.5 rounded-lg transition-all flex items-center gap-1 ${
              filterType === 'NULL'
                ? 'bg-white dark:bg-slate-700 text-amber-600 dark:text-amber-400 shadow-sm font-bold'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            <ShieldAlert className="w-3.5 h-3.5" />
            <span>Null Allowance Audit ({nullCount})</span>
          </button>

          <button
            type="button"
            onClick={() => setFilterType('DUTY_OF_CARE')}
            className={`px-3 py-1.5 rounded-lg transition-all flex items-center gap-1 ${
              filterType === 'DUTY_OF_CARE'
                ? 'bg-white dark:bg-slate-700 text-emerald-600 dark:text-emerald-400 shadow-sm font-bold'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            <MapPin className="w-3.5 h-3.5" />
            <span>Duty of Care ({dutyCount})</span>
          </button>
        </div>
      </div>

      {/* Employee List Table */}
      <div className="rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm overflow-hidden">
        <div className="overflow-x-auto" role="region" aria-label="Employee directory" tabIndex={0}>
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100 dark:bg-slate-900 text-slate-600 dark:text-slate-400 font-semibold uppercase">
              <tr>
                <th className="px-3 py-3">Employee ID & Name</th>
                <th className="px-3 py-3">Division & Dept</th>
                <th className="px-3 py-3">Designation & Location</th>
                <th className="px-3 py-3 text-right">Quarterly Allowance</th>
                <th className="px-3 py-3 text-right">Flown Spend (INR)</th>
                <th className="px-3 py-3 text-center font-mono whitespace-nowrap">Flown Trips</th>
                <th className="px-3 py-3 text-center">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
              {loading ? (
                Array.from({ length: 6 }).map((_, i) => (
                  <tr key={i} className="animate-pulse">
                    <td className="p-3.5"><div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-32 mb-1"></div><div className="h-2.5 bg-slate-200 dark:bg-slate-700 rounded w-16"></div></td>
                    <td className="p-3.5"><div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-24"></div></td>
                    <td className="p-3.5"><div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-28"></div></td>
                    <td className="p-3.5 text-right"><div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-20 ml-auto"></div></td>
                    <td className="p-3.5 text-right"><div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-20 ml-auto"></div></td>
                    <td className="p-3.5 text-center"><div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-10 mx-auto"></div></td>
                    <td className="p-3.5 text-center"><div className="h-6 bg-slate-200 dark:bg-slate-700 rounded w-16 mx-auto"></div></td>
                  </tr>
                ))
              ) : fetchError ? (
                <tr><td colSpan={7} className="p-6"><ErrorAlert message={fetchError} onRetry={fetchEmployees} /></td></tr>
              ) : visibleEmployees.map((e) => (
                <tr key={e.employee_id} className={`hover:bg-slate-50 dark:hover:bg-slate-700/50 ${e.is_allowance_null ? 'bg-amber-50/40 dark:bg-amber-950/20' : ''}`}>
                  <td className="px-3 py-3">
                    <div className="font-bold text-slate-900 dark:text-white flex flex-wrap items-center gap-1.5">
                      <span>{e.employee_name}</span>
                      {e.is_allowance_null && (
                        <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-900/60 dark:text-amber-300">
                          Null Allowance
                        </span>
                      )}
                      <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                        e.live_status === 'On Trip'
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300'
                          : e.live_status === 'Upcoming Trip'
                          ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300'
                          : 'bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300'
                      }`}>
                        {e.live_status || 'In Base Office'}
                      </span>
                    </div>
                    <div className="font-mono text-[11px] text-blue-600 dark:text-blue-400">{e.employee_id} • Mgr: {e.manager_id || 'MGR-5001'}</div>
                  </td>
                  <td className="px-3 py-3">
                    <div className="font-semibold text-slate-800 dark:text-slate-200">{e.business_unit}</div>
                    <div className="text-slate-500 text-[11px]">{e.department}</div>
                  </td>
                  <td className="px-3 py-3">
                    <div className="text-slate-800 dark:text-slate-200">{e.designation} • {e.location}</div>
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">
                      {e.flown_trips > 0 ? `${e.current_location} • ${e.current_hotel}` : 'No active travel'}
                    </div>
                  </td>
                  <td className="p-3.5 text-right font-mono font-bold">
                    {e.is_allowance_null ? (
                      <span className="text-amber-600 dark:text-amber-400 italic">NULL (Unassigned)</span>
                    ) : (
                      <span className="text-slate-900 dark:text-white">₹{e.quarterly_allowance_inr?.toLocaleString('en-IN')}</span>
                    )}
                  </td>
                  <td className="p-3.5 text-right font-mono font-bold text-slate-900 dark:text-white">
                    ₹{e.total_spend_inr.toLocaleString('en-IN')}
                  </td>
                  <td className="p-3.5 text-center font-mono font-bold text-blue-600 dark:text-blue-400">
                    {e.flown_trips} Trips
                  </td>
                  <td className="p-3.5 text-center">
                    <div className="flex items-center justify-center gap-2">
                      <button
                        type="button"
                        onClick={() => setSelectedEmpId(e.employee_id)}
                        className="p-1.5 rounded-lg bg-blue-50 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400 hover:bg-blue-100 cursor-pointer"
                        title="View Full Profile"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            const res = await axios.get(`/api/employees/${e.employee_id}/visitation-report.pdf`, { responseType: 'blob' });
                            const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
                            const a = document.createElement('a');
                            a.href = url;
                            a.download = `Visitation_Report_${e.employee_id}.pdf`;
                            document.body.appendChild(a);
                            a.click();
                            a.remove();
                            window.URL.revokeObjectURL(url);
                          } catch (err) {
                            alert('Failed to download visitation report PDF.');
                          }
                        }}
                        className="p-1.5 rounded-lg bg-emerald-50 dark:bg-emerald-900/40 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-100 cursor-pointer"
                        title="Download Employee Visitation Report (PDF)"
                      >
                        <FileText className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteEmployee(e.employee_id)}
                        className="p-1.5 rounded-lg bg-rose-50 dark:bg-rose-900/40 text-rose-600 dark:text-rose-400 hover:bg-rose-100 cursor-pointer"
                        title="Delete Employee"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!loading && pages > 1 && (
          <nav aria-label="Employee pages" className="flex flex-wrap items-center justify-center gap-2 p-2 text-sm dark:text-white">
            <button className="p-3 disabled:opacity-50" disabled={current === 1}
              onClick={() => setPage(current - 1)}>Previous</button>
            <span aria-live="polite">{current} / {pages}</span>
            <button className="p-3 disabled:opacity-50" disabled={current === pages}
              onClick={() => setPage(current + 1)}>Next</button>
          </nav>
        )}
      </div>

      {/* Single Employee Detail Modal */}
      {selectedEmpId && (
        <EmployeeDetailModal
          employeeId={selectedEmpId}
          onClose={() => setSelectedEmpId(null)}
          onAllowanceUpdated={() => fetchEmployees()}
        />
      )}

      {/* Add Employee / Import CSV Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-xs flex items-center justify-center z-50 p-4">
          <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 max-w-lg w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-700 pb-3">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <FileSpreadsheet className="w-5 h-5 text-blue-600" />
                <span>Import CSV / Employee Records</span>
              </h3>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                className="text-slate-400 hover:text-slate-600 text-sm font-bold"
              >
                ✕
              </button>
            </div>

            {/* Modal Subtabs */}
            <div className="flex border-b border-slate-200 dark:border-slate-700 text-xs font-bold">
              <button
                type="button"
                onClick={() => setModalTab('csv')}
                className={`pb-2 px-3 border-b-2 flex items-center gap-1.5 ${
                  modalTab === 'csv'
                    ? 'border-blue-600 text-blue-600 dark:text-blue-400'
                    : 'border-transparent text-slate-500 hover:text-slate-700'
                }`}
              >
                <FileSpreadsheet className="w-4 h-4" />
                <span>Upload CSV</span>
              </button>

              <button
                type="button"
                onClick={() => setModalTab('single')}
                className={`pb-2 px-3 border-b-2 flex items-center gap-1.5 ${
                  modalTab === 'single'
                    ? 'border-blue-600 text-blue-600 dark:text-blue-400'
                    : 'border-transparent text-slate-500 hover:text-slate-700'
                }`}
              >
                <User className="w-4 h-4" />
                <span>Create Single Profile</span>
              </button>
            </div>

            {/* Tab 1: CSV Upload */}
            {modalTab === 'csv' && (
              <form onSubmit={handleCSVUpload} className="space-y-4 text-xs">
                <p>Include employee_id and employee_name for new employees. Import tickets separately on the Pipeline page.</p>
                {importError && <p role="alert" className="text-red-600">{importError}</p>}
                <div>
                  <label className="block text-slate-700 dark:text-slate-300 font-semibold mb-1">Select Employee Directory CSV File</label>
                  <input
                    type="file"
                    accept=".csv"
                    required
                    onChange={(e) => { setImportError(''); setCsvFile(e.target.files[0]); }}
                    className="w-full text-slate-500 file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 cursor-pointer"
                  />
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowAddModal(false)}
                    className="px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={uploading || !csvFile}
                    className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold disabled:opacity-50"
                  >
                    {uploading ? 'Processing CSV...' : 'Import CSV'}
                  </button>
                </div>
              </form>
            )}

            {/* Tab 2: Single Form */}
            {modalTab === 'single' && (
              <form onSubmit={handleAddEmployee} className="space-y-3 text-xs">
                <div>
                  <label className="block text-slate-700 dark:text-slate-300 font-semibold mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g. Shalini Roy"
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white"
                  />
                </div>

                <div>
                  <label className="block text-slate-700 dark:text-slate-300 font-semibold mb-1">Corporate Email</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="e.g. shalini.roy@travelintelligence.com"
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-slate-700 dark:text-slate-300 font-semibold mb-1">Business Division</label>
                    <select
                      value={bu}
                      onChange={(e) => setBu(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white"
                    >
                      <option value="Global Technology">Global Technology</option>
                      <option value="Finance & Actuarial">Finance & Actuarial</option>
                      <option value="Operations & Risk">Operations & Risk</option>
                      <option value="Executive Leadership">Executive Leadership</option>
                      <option value="Human Resources">Human Resources</option>
                      <option value="Sales & Marketing">Sales & Marketing</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-slate-700 dark:text-slate-300 font-semibold mb-1">Department</label>
                    <input
                      type="text"
                      required
                      value={dept}
                      onChange={(e) => setDept(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-slate-700 dark:text-slate-300 font-semibold mb-1">Designation</label>
                    <input
                      type="text"
                      required
                      value={designation}
                      onChange={(e) => setDesignation(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white"
                    />
                  </div>

                  <div>
                    <label className="block text-slate-700 dark:text-slate-300 font-semibold mb-1">Office Location</label>
                    <input
                      type="text"
                      required
                      value={location}
                      onChange={(e) => setLocation(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white"
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowAddModal(false)}
                    className="px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold"
                  >
                    Save Employee Profile
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
