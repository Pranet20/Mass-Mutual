import React, { useState, useEffect } from 'react';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Sidebar } from './components/Sidebar';
import { Navbar } from './components/Navbar';
import { LoginModal } from './components/LoginModal';
import ErrorBoundary from './components/ErrorBoundary';
import PrivacyPolicyModal from './components/PrivacyPolicyModal';
import AccountDeletionModal from './components/AccountDeletionModal';
import analytics from './utils/analytics';

import { Menu, X } from 'lucide-react';

const EmployeePortal = React.lazy(() => import('./pages/EmployeePortal').then(m => ({ default: m.EmployeePortal })));
const Dashboard = React.lazy(() => import('./pages/Dashboard').then(m => ({ default: m.Dashboard })));
const Employees = React.lazy(() => import('./pages/Employees').then(m => ({ default: m.Employees })));
const Pipeline = React.lazy(() => import('./pages/Pipeline').then(m => ({ default: m.Pipeline })));
const Forecasting = React.lazy(() => import('./pages/Forecasting').then(m => ({ default: m.Forecasting })));
const Reports = React.lazy(() => import('./pages/Reports').then(m => ({ default: m.Reports })));
const Assistant = React.lazy(() => import('./pages/Assistant').then(m => ({ default: m.Assistant })));
const PowerBI = React.lazy(() => import('./pages/PowerBI').then(m => ({ default: m.PowerBI })));

const loading = <p role="status" className="p-6 text-slate-500">Loading workspace…</p>;

const MainLayout = () => {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [showPrivacyModal, setShowPrivacyModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);

  useEffect(() => {
    analytics.init();
    analytics.trackPageView(activeTab);
  }, [activeTab]);

  const drawer = React.useRef(null);
  useEffect(() => {
    const desktop = window.matchMedia('(min-width: 1024px)');
    const close = () => drawer.current?.close();
    desktop.addEventListener('change', close);
    return () => desktop.removeEventListener('change', close);
  }, []);

  // If user is not logged in, render the LoginModal over the screen
  if (!user) {
    return (
      <>
        <LoginModal onOpenPrivacyPolicy={() => setShowPrivacyModal(true)} />
        <PrivacyPolicyModal isOpen={showPrivacyModal} onClose={() => setShowPrivacyModal(false)} />
      </>
    );
  }

  // If user is logged in as Employee, render dedicated EmployeePortal
  if (user.role === 'employee') {
    return (
      <>
        <React.Suspense fallback={loading}>
          <EmployeePortal
            onOpenPrivacyPolicy={() => setShowPrivacyModal(true)}
            onOpenAccountDeletion={() => setShowDeleteModal(true)}
          />
        </React.Suspense>
        <PrivacyPolicyModal isOpen={showPrivacyModal} onClose={() => setShowPrivacyModal(false)} />
        <AccountDeletionModal
          isOpen={showDeleteModal}
          onClose={() => setShowDeleteModal(false)}
          onDeleted={logout}
        />
      </>
    );
  }

  // Manager Role Layout
  const renderContent = () => {
    switch (activeTab) {
      case 'dashboard':
        return <Dashboard onNavigateToPowerBI={() => setActiveTab('powerbi')} />;
      case 'employees':
        return <Employees />;
      case 'pipeline':
        return <Pipeline />;
      case 'reports':
        return <Reports />;
      case 'assistant':
        return <Assistant />;
      case 'forecasting':
        return <Forecasting />;
      case 'powerbi':
        return <PowerBI />;
      default:
        return <Dashboard />;
    }
  };

  const navigation = (
    <Sidebar
      activeTab={activeTab}
      setActiveTab={tab => { drawer.current?.close(); setActiveTab(tab); }}
      onOpenPrivacyPolicy={() => { drawer.current?.close(); setShowPrivacyModal(true); }}
      onOpenAccountDeletion={() => { drawer.current?.close(); setShowDeleteModal(true); }}
    />
  );

  return (
    <div className="flex h-dvh bg-slate-50 dark:bg-slate-900 overflow-hidden">
      <div className="hidden lg:flex overflow-y-auto">{navigation}</div>
      <dialog ref={drawer} aria-label="Manager navigation"
        className="m-0 h-dvh max-h-none bg-white dark:bg-slate-800 backdrop:bg-black/50"
        onClick={event => { if (event.target === drawer.current) drawer.current.close(); }}>
        <button aria-label="Close navigation" className="ml-auto block p-3 dark:text-white"
          onClick={() => drawer.current.close()}><X size={20} /></button>
        {navigation}
      </dialog>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Navbar
          menu={<button aria-label="Open navigation" aria-haspopup="dialog"
            className="lg:hidden p-3 dark:text-white" onClick={() => drawer.current.showModal()}>
            <Menu size={20} />
          </button>}
          activeTab={activeTab}
          onOpenPrivacyPolicy={() => setShowPrivacyModal(true)}
          onOpenAccountDeletion={() => setShowDeleteModal(true)}
        />
        <main key={activeTab} className="manager-workspace flex-1 overflow-y-auto">
          <ErrorBoundary>
            <React.Suspense fallback={loading}>{renderContent()}</React.Suspense>
          </ErrorBoundary>
        </main>
      </div>

      <PrivacyPolicyModal isOpen={showPrivacyModal} onClose={() => setShowPrivacyModal(false)} />
      <AccountDeletionModal
        isOpen={showDeleteModal}
        onClose={() => setShowDeleteModal(false)}
        onDeleted={logout}
      />
    </div>
  );
};

export default function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider>
        <AuthProvider>
          <MainLayout />
        </AuthProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}
