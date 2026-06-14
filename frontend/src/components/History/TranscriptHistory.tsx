import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Search, Calendar, FileText, Trash2, ArrowUpRight, ShieldAlert } from 'lucide-react';

interface HistoryItem {
  id: number;
  title: string;
  patient_name: string | null;
  date: string | null;
  created_at: string;
  symptoms: string[];
  quality_score: number;
  quality_category: string;
  risk_level: string;
  risk_probability: number;
}

interface TranscriptHistoryProps {
  onSelectTranscript: (id: number) => void;
  refreshTrigger: number;
  onRefreshCompleted: () => void;
}

export const TranscriptHistory: React.FC<TranscriptHistoryProps> = ({ 
  onSelectTranscript, 
  refreshTrigger,
  onRefreshCompleted
}) => {
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [filteredHistory, setFilteredHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Search & Filter state
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('All');

  const fetchHistory = async () => {
    try {
      const res = await api.get('/transcripts/history');
      setHistory(res.data);
      setFilteredHistory(res.data);
    } catch (e) {
      setError('Failed to load transaction audit logs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  // Trigger reload when new analysis is completed
  useEffect(() => {
    if (refreshTrigger > 0) {
      fetchHistory().then(() => onRefreshCompleted());
    }
  }, [refreshTrigger]);

  // Apply filters on search or drop changes
  useEffect(() => {
    let result = history;
    
    if (search.trim() !== '') {
      const q = search.toLowerCase();
      result = result.filter(item => 
        item.title.toLowerCase().includes(q) || 
        (item.patient_name && item.patient_name.toLowerCase().includes(q))
      );
    }

    if (riskFilter !== 'All') {
      result = result.filter(item => item.risk_level === riskFilter);
    }

    setFilteredHistory(result);
  }, [search, riskFilter, history]);

  const handleDelete = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!window.confirm('Are you sure you want to delete this transcript audit?')) {
      return;
    }

    try {
      await api.delete(`/transcripts/${id}`);
      setHistory(prev => prev.filter(item => item.id !== id));
    } catch (err) {
      alert('Delete failed.');
    }
  };

  if (loading) {
    return (
      <div className="h-64 flex flex-col items-center justify-center text-center glass-panel rounded-2xl">
        <span className="text-gray-400 text-sm">Loading historical transcripts audit logs...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-clinical-400 to-indigo-400">
          Historical Audit Records & Logs
        </h1>
        <p className="text-gray-400 text-sm mt-1">
          Review, analyze, and query previous medical dictation audit transcripts.
        </p>
      </div>

      <div className="flex flex-col md:flex-row gap-4 items-center justify-between border-b border-gray-800 pb-4">
        {/* Search */}
        <div className="relative w-full md:w-80">
          <Search className="absolute left-3.5 top-3 h-4.5 w-4.5 text-gray-500" />
          <input 
            type="text" 
            placeholder="Search by title or patient..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-gray-900 border border-gray-800 rounded-xl pl-10 pr-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-clinical-500 transition-colors text-sm"
          />
        </div>

        {/* Filter Dropdown */}
        <div className="flex items-center gap-3 w-full md:w-auto shrink-0 justify-end">
          <span className="text-xs text-gray-400 font-semibold uppercase tracking-wider">Risk Level:</span>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="bg-gray-900 border border-gray-800 rounded-xl px-4 py-2 text-white focus:outline-none focus:border-clinical-500 transition-colors text-sm"
          >
            <option value="All">All Levels</option>
            <option value="Low">Low Risk</option>
            <option value="Moderate">Moderate Risk</option>
            <option value="High">High Risk</option>
          </select>
        </div>
      </div>

      {error ? (
        <div className="p-4 bg-red-950/20 border border-red-900/40 rounded-xl text-red-400 text-sm flex items-center gap-2">
          <ShieldAlert className="h-5 w-5" />
          <span>{error}</span>
        </div>
      ) : filteredHistory.length > 0 ? (
        <div className="glass-panel overflow-hidden rounded-2xl border border-gray-800">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-gray-850 bg-gray-900/40 text-[10px] text-gray-400 font-bold uppercase tracking-wider">
                  <th className="py-4 px-6">Audit File & Patient</th>
                  <th className="py-4 px-6">Symptoms Extracted</th>
                  <th className="py-4 px-6">Quality Rating</th>
                  <th className="py-4 px-6">Risk Profile</th>
                  <th className="py-4 px-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-850 text-sm text-gray-300">
                {filteredHistory.map((item) => (
                  <tr 
                    key={item.id} 
                    onClick={() => onSelectTranscript(item.id)}
                    className="hover:bg-gray-900/30 cursor-pointer transition-colors group"
                  >
                    {/* Title & Patient */}
                    <td className="py-4 px-6">
                      <div className="flex items-start gap-3">
                        <FileText className="h-5 w-5 text-clinical-400 shrink-0 mt-0.5" />
                        <div>
                          <span className="font-semibold text-white block group-hover:text-clinical-400 transition-colors">{item.title}</span>
                          <div className="flex items-center gap-2 mt-1 text-xs text-gray-500">
                            <span>Patient: {item.patient_name || 'N/A'}</span>
                            <span>•</span>
                            <div className="flex items-center gap-1">
                              <Calendar className="h-3.5 w-3.5" />
                              <span>{item.date || new Date(item.created_at).toLocaleDateString()}</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    </td>

                    {/* Symptoms */}
                    <td className="py-4 px-6">
                      <div className="flex flex-wrap gap-1.5 max-w-xs">
                        {item.symptoms.length > 0 ? (
                          item.symptoms.map(s => (
                            <span key={s} className="px-2 py-0.5 bg-gray-800 text-gray-300 text-[10px] font-semibold rounded capitalize">
                              {s}
                            </span>
                          ))
                        ) : (
                          <span className="text-gray-650 text-xs italic">None</span>
                        )}
                      </div>
                    </td>

                    {/* Quality Score */}
                    <td className="py-4 px-6">
                      <div className="flex items-center gap-2">
                        <div className="flex flex-col">
                          <span className="font-extrabold text-white">{Math.round(item.quality_score)}/100</span>
                          <span className={`text-[10px] font-bold uppercase ${
                            item.quality_category === 'Good' ? 'text-emerald-400' : 
                            item.quality_category === 'Average' ? 'text-amber-400' : 'text-rose-400'
                          }`}>
                            {item.quality_category}
                          </span>
                        </div>
                      </div>
                    </td>

                    {/* Risk Level */}
                    <td className="py-4 px-6">
                      <div className="flex items-center gap-2">
                        <div className="flex flex-col">
                          <span className={`font-bold ${
                            item.risk_level === 'High' ? 'text-rose-400 font-extrabold' : 
                            item.risk_level === 'Moderate' ? 'text-amber-400' : 'text-emerald-400'
                          }`}>
                            {item.risk_level} Risk
                          </span>
                          <span className="text-[10px] text-gray-500 font-mono mt-0.5">
                            Prob: {Math.round(item.risk_probability * 100)}%
                          </span>
                        </div>
                      </div>
                    </td>

                    {/* Actions */}
                    <td className="py-4 px-6 text-right">
                      <div className="flex items-center justify-end gap-3">
                        <button 
                          onClick={(e) => { e.stopPropagation(); onSelectTranscript(item.id); }}
                          className="p-1.5 bg-clinical-950/40 hover:bg-clinical-900 border border-clinical-800 text-clinical-400 rounded-lg transition-colors"
                          title="Open Analysis"
                        >
                          <ArrowUpRight className="h-4.5 w-4.5" />
                        </button>
                        
                        <button 
                          onClick={(e) => handleDelete(item.id, e)}
                          className="p-1.5 bg-red-950/40 hover:bg-red-900 border border-red-900/50 text-red-400 rounded-lg transition-colors"
                          title="Delete Audit"
                        >
                          <Trash2 className="h-4.5 w-4.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="h-64 flex flex-col items-center justify-center text-center glass-panel rounded-2xl">
          <FileText className="h-12 w-12 text-gray-600 mb-3" />
          <h4 className="text-white font-bold mb-1">No Historical Audits Match</h4>
          <p className="text-xs text-gray-500">Refine your search parameters or run a new clinical dictation evaluation.</p>
        </div>
      )}
    </div>
  );
};
