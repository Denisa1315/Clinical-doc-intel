import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Dashboard } from './components/Dashboard/Dashboard';
import { TranscriptHistory } from './components/History/TranscriptHistory';
import { ModelMetrics } from './components/Metrics/ModelMetrics';
import { 
  Activity, History, BarChart3, LogOut, Shield, HeartPulse, User, Mail, Lock, Sparkles
} from 'lucide-react';

const AppContent: React.FC = () => {
  const { user, login, register, logout, loading } = useAuth();
  
  // Navigation State
  const [currentView, setCurrentView] = useState<'dashboard' | 'history' | 'metrics'>('dashboard');
  const [selectedTranscriptId, setSelectedTranscriptId] = useState<number | null>(null);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  // Login/Signup form states
  const [isLoginView, setIsLoginView] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('Clinician');
  const [formError, setFormError] = useState<string | null>(null);
  const [formLoading, setFormLoading] = useState(false);

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setFormError('All fields are required.');
      return;
    }
    setFormLoading(true);
    setFormError(null);
    try {
      if (isLoginView) {
        await login(email, password);
      } else {
        await register(email, password, role);
        // Automatically toggle to login view on registration success
        setIsLoginView(true);
        setFormError('Account created successfully. Please login.');
      }
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'Authentication failed. Please verify connection.');
    } finally {
      setFormLoading(false);
    }
  };

  const handleSelectHistoryItem = (id: number) => {
    setSelectedTranscriptId(id);
    setCurrentView('dashboard');
  };

  if (loading) {
    return (
      <div className="h-screen w-screen flex flex-col items-center justify-center bg-dark-bg text-white">
        <HeartPulse className="h-12 w-12 text-clinical-500 animate-pulse mb-3" />
        <span className="text-gray-400 font-medium">Initializing Clinical Documentation Intelligence System...</span>
      </div>
    );
  }

  // Not logged in -> Show premium glassmorphic authentication screen
  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4 relative overflow-hidden bg-dark-bg">
        {/* Decorative background glow blobs */}
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-clinical-500/10 rounded-full blur-[100px]" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-indigo-500/10 rounded-full blur-[100px]" />

        <div className="w-full max-w-md glass-panel p-8 rounded-3xl relative">
          <div className="flex flex-col items-center mb-6">
            <div className="h-12 w-12 rounded-xl bg-gradient-to-tr from-clinical-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-clinical-500/20 mb-3">
              <HeartPulse className="h-7 w-7 text-white" />
            </div>
            <h2 className="text-2xl font-black text-white font-sans tracking-tight">CDIS Platform</h2>
            <p className="text-gray-450 text-xs text-center mt-1">
              AI-Powered Medical Transcript Quality Assessment & Risk Profiler
            </p>
          </div>

          <form onSubmit={handleAuthSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Email Address</label>
              <div className="relative">
                <Mail className="absolute left-3 top-3 h-4.5 w-4.5 text-gray-500" />
                <input 
                  type="email" 
                  placeholder="name@hospital.org"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  className="w-full bg-gray-900 border border-gray-800 rounded-xl pl-10 pr-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-clinical-500 transition-colors text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-3 h-4.5 w-4.5 text-gray-500" />
                <input 
                  type="password" 
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="w-full bg-gray-900 border border-gray-800 rounded-xl pl-10 pr-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-clinical-500 transition-colors text-sm"
                />
              </div>
            </div>

            {!isLoginView && (
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Account Role</label>
                <div className="relative">
                  <Shield className="absolute left-3 top-3 h-4.5 w-4.5 text-gray-500" />
                  <select 
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                    className="w-full bg-gray-900 border border-gray-800 rounded-xl pl-10 pr-4 py-2.5 text-white focus:outline-none focus:border-clinical-500 transition-colors text-sm appearance-none"
                  >
                    <option value="Clinician">Clinician (Default)</option>
                    <option value="Admin">Administrator</option>
                  </select>
                </div>
              </div>
            )}

            {formError && (
              <div className="p-3 bg-red-950/20 border border-red-900/40 rounded-xl text-red-400 text-xs text-center font-medium">
                {formError}
              </div>
            )}

            <button 
              type="submit" 
              disabled={formLoading}
              className="w-full bg-gradient-to-r from-clinical-600 to-indigo-600 hover:from-clinical-500 hover:to-indigo-500 text-white font-bold py-3 rounded-xl shadow-lg shadow-clinical-950/50 hover:shadow-clinical-500/25 transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer text-sm"
            >
              {formLoading ? 'Authenticating...' : isLoginView ? 'Sign In' : 'Create Account'}
            </button>
          </form>

          <div className="mt-6 text-center">
            <button 
              onClick={() => { setIsLoginView(!isLoginView); setFormError(null); }}
              className="text-xs text-clinical-400 hover:text-clinical-300 transition-colors font-semibold"
            >
              {isLoginView ? "Don't have an account? Sign up" : 'Already registered? Sign in'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col">
      {/* Premium Header Layout */}
      <header className="glass-panel sticky top-0 z-50 w-full border-b border-gray-800/80 px-6 py-4 flex items-center justify-between backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-lg bg-gradient-to-tr from-clinical-600 to-indigo-600 flex items-center justify-center shadow shadow-clinical-500/20">
            <HeartPulse className="h-6 w-6 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-extrabold tracking-tight text-white font-sans text-md md:text-lg">CDIS Intelligence</span>
              <span className="text-[9px] bg-clinical-950 border border-clinical-900 text-clinical-400 font-bold px-1.5 py-0.5 rounded-full uppercase tracking-widest hidden sm:inline-block">v1.0</span>
            </div>
            <span className="text-[10px] text-gray-450 block leading-tight hidden md:block">Clinical Documentation Intelligence System</span>
          </div>
        </div>

        {/* Header navigation */}
        <nav className="flex items-center gap-1 sm:gap-2">
          <button 
            onClick={() => setCurrentView('dashboard')}
            className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all cursor-pointer ${
              currentView === 'dashboard' 
                ? 'bg-clinical-950/40 border border-clinical-800 text-clinical-400' 
                : 'text-gray-400 hover:text-white hover:bg-gray-900/30 border border-transparent'
            }`}
          >
            <Activity className="h-4 w-4" />
            <span className="hidden sm:inline">Workspace</span>
          </button>
          
          <button 
            onClick={() => setCurrentView('history')}
            className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all cursor-pointer ${
              currentView === 'history' 
                ? 'bg-clinical-950/40 border border-clinical-800 text-clinical-400' 
                : 'text-gray-400 hover:text-white hover:bg-gray-900/30 border border-transparent'
            }`}
          >
            <History className="h-4 w-4" />
            <span className="hidden sm:inline">Audit Logs</span>
          </button>

          <button 
            onClick={() => setCurrentView('metrics')}
            className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all cursor-pointer ${
              currentView === 'metrics' 
                ? 'bg-clinical-950/40 border border-clinical-800 text-clinical-400' 
                : 'text-gray-400 hover:text-white hover:bg-gray-900/30 border border-transparent'
            }`}
          >
            <BarChart3 className="h-4 w-4" />
            <span className="hidden sm:inline">Model Benchmarks</span>
          </button>
        </nav>

        {/* User Profile / Logout */}
        <div className="flex items-center gap-4 border-l border-gray-800 pl-4">
          <div className="flex items-center gap-2">
            <div className="h-8.5 w-8.5 rounded-full bg-gray-900 border border-gray-850 flex items-center justify-center text-clinical-400">
              <User className="h-4 w-4" />
            </div>
            <div className="flex flex-col hidden lg:flex">
              <span className="text-xs font-bold text-white leading-tight">{user.email}</span>
              <span className="text-[9px] text-gray-500 font-semibold uppercase tracking-wider">{user.role}</span>
            </div>
          </div>
          
          <button 
            onClick={logout}
            className="p-2 bg-gray-900/40 hover:bg-red-950/20 border border-gray-800 hover:border-red-900/50 text-gray-400 hover:text-red-400 rounded-xl transition-all cursor-pointer"
            title="Log Out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </header>

      {/* Main Workspace Frame */}
      <main className="flex-1 w-full max-w-7xl mx-auto px-6 py-8">
        {currentView === 'dashboard' && (
          <Dashboard 
            onAnalysisComplete={() => setRefreshTrigger(prev => prev + 1)}
            selectedTranscriptId={selectedTranscriptId}
            setSelectedTranscriptId={setSelectedTranscriptId}
          />
        )}
        {currentView === 'history' && (
          <TranscriptHistory 
            onSelectTranscript={handleSelectHistoryItem}
            refreshTrigger={refreshTrigger}
            onRefreshCompleted={() => setRefreshTrigger(0)}
          />
        )}
        {currentView === 'metrics' && (
          <ModelMetrics />
        )}
      </main>
    </div>
  );
};

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
