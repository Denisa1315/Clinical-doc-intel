import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { 
  FileText, Activity, AlertTriangle, CheckCircle, BarChart3, HelpCircle, 
  Send, Sparkles, BookOpen, AlertOctagon, TrendingUp, RefreshCw, Trash2
} from 'lucide-react';

interface Entity {
  symptoms: string[];
  diseases: string[];
  medications: string[];
  duration: string;
  severity: string;
  radiation: string;
  temperature: string;
  associated_symptoms: string[];
  trigger_factors: string[];
  risk_factors: string[];
  family_history: string;
  travel_history: string;
  medication_history: string;
}

interface GapInfo {
  is_missing: boolean;
  confidence: number;
}

interface ShapItem {
  feature: string;
  value: number;
  impact: string;
}

interface GlobalImportance {
  feature: string;
  importance: number;
}

interface AnalysisData {
  transcript: {
    id: number;
    title: string;
    raw_text: string;
    patient_name: string;
    date: string;
  };
  entities: Entity;
  quality: {
    score: number;
    category: string;
    model_used: string;
  };
  gaps: Record<string, GapInfo>;
  risk: {
    risk_level: string;
    probability: number;
  };
  explanation: {
    base_value: number;
    prediction_value: number;
    contributions: ShapItem[];
    global_importance: GlobalImportance[];
  };
  recommendation: string;
}

interface DashboardProps {
  onAnalysisComplete: () => void;
  selectedTranscriptId: number | null;
  setSelectedTranscriptId: (id: number | null) => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ 
  onAnalysisComplete, 
  selectedTranscriptId, 
  setSelectedTranscriptId 
}) => {
  // Input fields
  const [title, setTitle] = useState('');
  const [patientName, setPatientName] = useState('');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);
  const [rawText, setRawText] = useState('');
  
  // App states
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<AnalysisData | null>(null);
  const [activeTab, setActiveTab] = useState<'audit' | 'entities' | 'shap' | 'llm'>('audit');

  // Load selected transcript from history if ID is passed
  useEffect(() => {
    if (selectedTranscriptId) {
      const fetchDetail = async () => {
        setLoading(true);
        setError(null);
        try {
          const res = await api.get(`/transcripts/${selectedTranscriptId}`);
          setData(res.data);
          // Pre-populate input fields
          setTitle(res.data.transcript.title);
          setPatientName(res.data.transcript.patient_name || '');
          setDate(res.data.transcript.date || '');
          setRawText(res.data.transcript.raw_text);
        } catch (e: any) {
          setError(e.response?.data?.detail || 'Failed to load details.');
        } finally {
          setLoading(false);
        }
      };
      fetchDetail();
    }
  }, [selectedTranscriptId]);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rawText.trim() || !title.trim()) {
      setError('Title and Transcript Text are required.');
      return;
    }

    setLoading(true);
    setError(null);
    setData(null);

    try {
      const payload = {
        title,
        raw_text: rawText,
        patient_name: patientName || undefined,
        date: date || undefined
      };
      const res = await api.post('/transcripts/analyze', payload);
      setData(res.data);
      setSelectedTranscriptId(res.data.transcript.id);
      onAnalysisComplete(); // Refresh history list
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Analysis request failed. Make sure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  const handleClear = () => {
    setTitle('');
    setPatientName('');
    setDate(new Date().toISOString().split('T')[0]);
    setRawText('');
    setData(null);
    setError(null);
    setSelectedTranscriptId(null);
  };

  // Helper to highlight terms in the transcript view
  const renderHighlightedTranscript = () => {
    if (!data) return rawText;

    let highlightedText = rawText;
    const ents = data.entities;

    // Helper to escape regex special chars
    const escapeRegExp = (str: string) => str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

    // We collect all items and sort them by string length descending
    // to avoid shorter matches within longer ones (e.g. "chest pain" before "chest")
    const matches: { term: string; class: string; label: string }[] = [];

    ents.symptoms.forEach(s => matches.push({ term: s, class: 'entity-symptom', label: 'symptom' }));
    ents.diseases.forEach(d => matches.push({ term: d, class: 'entity-disease', label: 'disease' }));
    ents.medications.forEach(m => matches.push({ term: m, class: 'entity-medication', label: 'medication' }));
    
    if (ents.duration) matches.push({ term: ents.duration, class: 'entity-duration', label: 'duration' });
    if (ents.severity) matches.push({ term: ents.severity, class: 'entity-severity', label: 'severity' });

    // Sort matches descending by text length
    matches.sort((a, b) => b.term.length - a.term.length);

    // Apply replacement marks
    const uniqueMatches = Array.from(new Set(matches.map(m => m.term.toLowerCase())))
      .map(term => matches.find(m => m.term.toLowerCase() === term)!);

    uniqueMatches.forEach((m, idx) => {
      if (m.term.length < 2) return;
      const regex = new RegExp(`\\b(${escapeRegExp(m.term)})\\b`, 'gi');
      highlightedText = highlightedText.replace(regex, `##MARKER_${idx}_$1##`);
    });

    // Replace marks with HTML
    let finalHtml = highlightedText;
    uniqueMatches.forEach((m, idx) => {
      const classStr = `entity-highlight ${m.class}`;
      finalHtml = finalHtml.replaceAll(
        `##MARKER_${idx}_`, 
        `<span class="${classStr}" title="${m.label.toUpperCase()}: ${m.term}">`
      );
      // close span tag after mark value
      // we need to find occurrences of e.g. <span...>Value## and turn it into <span...>Value</span>
      // since the raw text was replaced with ##MARKER_idx_Value##, the tag is currently:
      // <span class="xxx">Value##
      // We search for ## and replace with </span>
    });
    
    finalHtml = finalHtml.replaceAll("##", "</span>");

    return <div className="leading-relaxed whitespace-pre-wrap text-gray-300" dangerouslySetInnerHTML={{ __html: finalHtml }} />;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight font-sans text-transparent bg-clip-text bg-gradient-to-r from-clinical-400 to-indigo-400">
            Transcript Audit Workspace
          </h1>
          <p className="text-gray-400 text-sm mt-1">
            Submit clinical transcription notes for real-time quality evaluation, gap mapping, and risk profiling.
          </p>
        </div>
        <button 
          onClick={handleClear}
          className="flex items-center justify-center gap-2 px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg border border-gray-700 transition-colors self-start md:self-auto"
        >
          <RefreshCw className="h-4 w-4" />
          <span>Clear Workspace</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Side: Input Panel / Highlighted Viewer */}
        <form onSubmit={handleAnalyze} className="lg:col-span-5 flex flex-col space-y-4 glass-panel p-6 rounded-2xl relative overflow-hidden">
          <div className="absolute top-0 left-0 w-2 h-full bg-clinical-500" />
          
          <h2 className="text-xl font-bold flex items-center gap-2 text-white border-b border-gray-800 pb-3">
            <FileText className="h-5 w-5 text-clinical-400" />
            <span>Transcription Records Entry</span>
          </h2>

          <div className="space-y-3">
            <div>
              <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Audit Record Title</label>
              <input 
                type="text" 
                placeholder="e.g., Cardiology Note - Angina Consultation"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                className="w-full bg-gray-900/60 border border-gray-850 focus:border-clinical-500 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none transition-colors"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Patient Alias / Initials</label>
                <input 
                  type="text" 
                  placeholder="e.g., John Doe"
                  value={patientName}
                  onChange={(e) => setPatientName(e.target.value)}
                  className="w-full bg-gray-900/60 border border-gray-850 focus:border-clinical-500 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none transition-colors"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Date</label>
                <input 
                  type="date" 
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  className="w-full bg-gray-900/60 border border-gray-850 focus:border-clinical-500 rounded-xl px-4 py-2.5 text-white focus:outline-none transition-colors"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Clinical Dictation Transcription</label>
              {data ? (
                <div className="w-full min-h-[300px] max-h-[400px] overflow-y-auto bg-gray-900/40 border border-gray-800 rounded-xl p-4 font-sans text-sm">
                  {renderHighlightedTranscript()}
                </div>
              ) : (
                <textarea 
                  placeholder="Type or paste medical transcript details here... e.g. 'Patient reports severe chest pain for 3 days radiating to left arm. Triggered by stairs. Reports family history of CAD.'"
                  value={rawText}
                  onChange={(e) => setRawText(e.target.value)}
                  required
                  rows={12}
                  className="w-full bg-gray-900/60 border border-gray-850 focus:border-clinical-500 rounded-xl p-4 text-white placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-clinical-500 transition-colors font-sans text-sm resize-none"
                />
              )}
            </div>
          </div>

          {error && (
            <div className="flex items-center gap-2 p-3 bg-red-950/40 border border-red-900/50 rounded-xl text-red-300 text-sm">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {!data ? (
            <button 
              type="submit" 
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-clinical-600 to-indigo-600 hover:from-clinical-500 hover:to-indigo-500 text-white font-semibold py-3 rounded-xl shadow-lg transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
            >
              {loading ? (
                <>
                  <RefreshCw className="h-5 w-5 animate-spin" />
                  <span>Analyzing Medical Text...</span>
                </>
              ) : (
                <>
                  <Send className="h-5 w-5" />
                  <span>Execute Clinical AI Audit</span>
                </>
              )}
            </button>
          ) : (
            <button 
              type="button"
              onClick={() => setData(null)}
              className="w-full flex items-center justify-center gap-2 bg-gray-800 hover:bg-gray-700 text-white font-semibold py-3 rounded-xl border border-gray-750 transition-all cursor-pointer"
            >
              <span>Edit Original Text</span>
            </button>
          )}
        </form>

        {/* Right Side: Analysis Dashboard */}
        <div className="lg:col-span-7 flex flex-col space-y-6">
          {data ? (
            <div className="flex flex-col space-y-6">
              
              {/* Core Scorecards Panel */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                
                {/* 1. Quality Gauge Card */}
                <div className="glass-panel p-5 rounded-2xl flex flex-col items-center justify-between text-center relative overflow-hidden">
                  <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-cyan-500 to-clinical-500" />
                  <span className="text-gray-400 text-xs font-semibold uppercase tracking-wider mb-2">Documentation Quality</span>
                  
                  {/* Gauge representation using SVG */}
                  <div className="relative flex items-center justify-center h-28 w-28">
                    <svg className="w-full h-full transform -rotate-90">
                      <circle cx="56" cy="56" r="46" stroke="rgba(255,255,255,0.05)" strokeWidth="8" fill="transparent" />
                      <circle 
                        cx="56" 
                        cy="56" 
                        r="46" 
                        stroke={data.quality.category === 'Good' ? '#10b981' : data.quality.category === 'Average' ? '#f59e0b' : '#f43f5e'} 
                        strokeWidth="8" 
                        fill="transparent" 
                        strokeDasharray={2 * Math.PI * 46}
                        strokeDashoffset={2 * Math.PI * 46 * (1 - data.quality.score / 100)}
                        strokeLinecap="round"
                        className="transition-all duration-1000 ease-out"
                      />
                    </svg>
                    <div className="absolute flex flex-col items-center justify-center">
                      <span className="text-2xl font-black text-white leading-none">{Math.round(data.quality.score)}</span>
                      <span className="text-[10px] text-gray-400 font-bold uppercase tracking-widest mt-1">SCORE</span>
                    </div>
                  </div>

                  <span className={`text-sm font-bold uppercase mt-3 px-3 py-1 rounded-full ${
                    data.quality.category === 'Good' ? 'bg-emerald-950/50 border border-emerald-900/50 text-emerald-400' : 
                    data.quality.category === 'Average' ? 'bg-amber-950/50 border border-amber-900/50 text-amber-400' : 
                    'bg-rose-950/50 border border-rose-900/50 text-rose-400'
                  }`}>
                    {data.quality.category} File
                  </span>
                </div>

                {/* 2. Diagnostic Risk Level */}
                <div className="glass-panel p-5 rounded-2xl flex flex-col items-center justify-between text-center relative overflow-hidden">
                  <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-indigo-500 to-rose-500" />
                  <span className="text-gray-400 text-xs font-semibold uppercase tracking-wider mb-2">Documentation-Risk</span>

                  <div className="relative flex items-center justify-center my-3">
                    {/* Pulsing glow ring for risk */}
                    <div className={`h-16 w-16 rounded-full flex items-center justify-center ${
                      data.risk.risk_level === 'High' ? 'bg-rose-950/40 border-2 border-rose-500 pulse-rose' : 
                      data.risk.risk_level === 'Moderate' ? 'bg-amber-950/40 border-2 border-amber-500' : 
                      'bg-emerald-950/40 border-2 border-emerald-500'
                    }`}>
                      <AlertOctagon className={`h-8 w-8 ${
                        data.risk.risk_level === 'High' ? 'text-rose-400' : 
                        data.risk.risk_level === 'Moderate' ? 'text-amber-400' : 
                        'text-emerald-400'
                      }`} />
                    </div>
                  </div>

                  <div className="flex flex-col items-center">
                    <span className="text-lg font-black text-white">{data.risk.risk_level} Risk</span>
                    <span className="text-xs text-gray-400 mt-1">Confidence: {Math.round(data.risk.probability * 100)}%</span>
                  </div>
                </div>

                {/* 3. Expected vs Present Audit */}
                <div className="glass-panel p-5 rounded-2xl flex flex-col justify-between relative overflow-hidden">
                  <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-emerald-500 to-indigo-500" />
                  <div className="text-center md:text-left mb-2">
                    <span className="text-gray-400 text-xs font-semibold uppercase tracking-wider">Completeness Audit</span>
                  </div>

                  <div className="flex flex-col items-center justify-center py-2 space-y-1">
                    <div className="flex items-baseline gap-1">
                      <span className="text-4xl font-extrabold text-white">
                        {Object.values(data.gaps).filter(g => !g.is_missing).length}
                      </span>
                      <span className="text-gray-500 text-lg">/</span>
                      <span className="text-xl font-bold text-gray-400">{Object.keys(data.gaps).length}</span>
                    </div>
                    <span className="text-xs font-semibold text-gray-400 text-center uppercase tracking-wide">Expected Fields Documented</span>
                  </div>

                  <div className="w-full bg-gray-900 rounded-full h-2.5 overflow-hidden border border-gray-800">
                    <div 
                      className="bg-gradient-to-r from-clinical-500 to-indigo-500 h-full rounded-full transition-all duration-1000" 
                      style={{ width: `${(Object.values(data.gaps).filter(g => !g.is_missing).length / Object.keys(data.gaps).length) * 100}%` }}
                    />
                  </div>
                </div>

              </div>

              {/* Navigation Tabs */}
              <div className="flex border-b border-gray-800 gap-2">
                <button
                  onClick={() => setActiveTab('audit')}
                  className={`flex items-center gap-2 px-5 py-3 text-sm font-semibold border-b-2 transition-all cursor-pointer ${
                    activeTab === 'audit' 
                      ? 'border-clinical-500 text-clinical-400 bg-clinical-950/20' 
                      : 'border-transparent text-gray-400 hover:text-white hover:bg-gray-900/30'
                  }`}
                >
                  <Activity className="h-4 w-4" />
                  <span>Gaps & Requirements Audit</span>
                </button>
                
                <button
                  onClick={() => setActiveTab('entities')}
                  className={`flex items-center gap-2 px-5 py-3 text-sm font-semibold border-b-2 transition-all cursor-pointer ${
                    activeTab === 'entities' 
                      ? 'border-clinical-500 text-clinical-400 bg-clinical-950/20' 
                      : 'border-transparent text-gray-400 hover:text-white hover:bg-gray-900/30'
                  }`}
                >
                  <BookOpen className="h-4 w-4" />
                  <span>Clinical Entities</span>
                </button>

                <button
                  onClick={() => setActiveTab('shap')}
                  className={`flex items-center gap-2 px-5 py-3 text-sm font-semibold border-b-2 transition-all cursor-pointer ${
                    activeTab === 'shap' 
                      ? 'border-clinical-500 text-clinical-400 bg-clinical-950/20' 
                      : 'border-transparent text-gray-400 hover:text-white hover:bg-gray-900/30'
                  }`}
                >
                  <BarChart3 className="h-4 w-4" />
                  <span>SHAP Explainability</span>
                </button>

                <button
                  onClick={() => setActiveTab('llm')}
                  className={`flex items-center gap-2 px-5 py-3 text-sm font-semibold border-b-2 transition-all cursor-pointer ${
                    activeTab === 'llm' 
                      ? 'border-clinical-500 text-clinical-400 bg-clinical-950/20' 
                      : 'border-transparent text-gray-400 hover:text-white hover:bg-gray-900/30'
                  }`}
                >
                  <Sparkles className="h-4 w-4" />
                  <span>AI Audit Recommendations</span>
                </button>
              </div>

              {/* Tab Contents */}
              <div className="glass-panel p-6 rounded-2xl min-h-[350px]">
                
                {/* 1. Gaps Audit Tab */}
                {activeTab === 'audit' && (
                  <div className="space-y-4">
                    <h3 className="text-lg font-bold text-white flex items-center gap-2">
                      <CheckCircle className="h-5 w-5 text-clinical-400" />
                      <span>Documentation Completeness Verification</span>
                    </h3>
                    <p className="text-sm text-gray-400">
                      The clinical rules engine mapped this dictation to documentation templates. Below are the verified metrics:
                    </p>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                      {Object.entries(data.gaps).map(([field, details]) => {
                        const displayName = field.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase());
                        return (
                          <div 
                            key={field} 
                            className={`flex items-center justify-between p-3.5 rounded-xl border ${
                              details.is_missing 
                                ? 'bg-rose-950/25 border-rose-900/40 text-rose-300' 
                                : 'bg-emerald-950/25 border-emerald-900/40 text-emerald-300'
                            }`}
                          >
                            <div className="flex items-center gap-3">
                              {details.is_missing ? (
                                <AlertTriangle className="h-5 w-5 text-rose-500 shrink-0" />
                              ) : (
                                <CheckCircle className="h-5 w-5 text-emerald-500 shrink-0" />
                              )}
                              <span className="font-semibold text-sm text-white">{displayName}</span>
                            </div>
                            
                            <div className="flex flex-col items-end shrink-0">
                              <span className="text-[10px] text-gray-400 uppercase tracking-widest font-bold">Confidence</span>
                              <span className="text-xs font-mono font-bold text-gray-200 mt-0.5">
                                {Math.round(details.confidence * 100)}%
                              </span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* 2. Clinical Entities Tab */}
                {activeTab === 'entities' && (
                  <div className="space-y-4">
                    <h3 className="text-lg font-bold text-white flex items-center gap-2">
                      <BookOpen className="h-5 w-5 text-clinical-400" />
                      <span>Extracted Clinical Concept Registry</span>
                    </h3>
                    <p className="text-sm text-gray-400">
                      Standardized clinical entities recognized in the transcription record by the Clinical NLP processing layer:
                    </p>

                    <div className="space-y-3 pt-2">
                      {/* Symptoms */}
                      <div className="p-3 bg-gray-900/40 border border-gray-800 rounded-xl">
                        <span className="text-xs font-bold text-red-300 uppercase tracking-wider block mb-1">Symptoms Identified</span>
                        <div className="flex flex-wrap gap-2 mt-1.5">
                          {data.entities.symptoms.length > 0 ? (
                            data.entities.symptoms.map(s => (
                              <span key={s} className="px-2.5 py-1 bg-red-950/50 border border-red-900/40 text-red-300 text-xs rounded-lg font-semibold capitalize">{s}</span>
                            ))
                          ) : (
                            <span className="text-gray-500 text-xs italic">No symptom keywords matched.</span>
                          )}
                        </div>
                      </div>

                      {/* Diseases */}
                      <div className="p-3 bg-gray-900/40 border border-gray-800 rounded-xl">
                        <span className="text-xs font-bold text-purple-300 uppercase tracking-wider block mb-1">Diseases & Pathologies</span>
                        <div className="flex flex-wrap gap-2 mt-1.5">
                          {data.entities.diseases.length > 0 ? (
                            data.entities.diseases.map(d => (
                              <span key={d} className="px-2.5 py-1 bg-purple-950/50 border border-purple-900/40 text-purple-300 text-xs rounded-lg font-semibold capitalize">{d}</span>
                            ))
                          ) : (
                            <span className="text-gray-500 text-xs italic">No disease matches found.</span>
                          )}
                        </div>
                      </div>

                      {/* Medications */}
                      <div className="p-3 bg-gray-900/40 border border-gray-800 rounded-xl">
                        <span className="text-xs font-bold text-blue-300 uppercase tracking-wider block mb-1">Medications & Therapeutics</span>
                        <div className="flex flex-wrap gap-2 mt-1.5">
                          {data.entities.medications.length > 0 ? (
                            data.entities.medications.map(m => (
                              <span key={m} className="px-2.5 py-1 bg-blue-950/50 border border-blue-900/40 text-blue-300 text-xs rounded-lg font-semibold capitalize">{m}</span>
                            ))
                          ) : (
                            <span className="text-gray-500 text-xs italic">No pharmacological agents identified.</span>
                          )}
                        </div>
                      </div>

                      {/* Secondary metrics */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="p-3 bg-gray-900/40 border border-gray-800 rounded-xl">
                          <span className="text-xs font-bold text-yellow-300 uppercase tracking-wider block mb-1.5">Temporal Details</span>
                          <p className="text-sm text-gray-200">
                            <span className="text-gray-400 mr-2 text-xs">Duration:</span> {data.entities.duration || <span className="text-red-400 italic text-xs">Missing</span>}
                          </p>
                          <p className="text-sm text-gray-200 mt-1">
                            <span className="text-gray-400 mr-2 text-xs">Severity:</span> {data.entities.severity || <span className="text-red-400 italic text-xs">Missing</span>}
                          </p>
                        </div>
                        <div className="p-3 bg-gray-900/40 border border-gray-800 rounded-xl">
                          <span className="text-xs font-bold text-emerald-300 uppercase tracking-wider block mb-1.5">Patient History Context</span>
                          <p className="text-sm text-gray-200">
                            <span className="text-gray-400 mr-2 text-xs">Family History:</span> {data.entities.family_history || <span className="text-red-400 italic text-xs">Missing</span>}
                          </p>
                          <p className="text-sm text-gray-200 mt-1">
                            <span className="text-gray-400 mr-2 text-xs">Radiation:</span> {data.entities.radiation || <span className="text-red-400 italic text-xs">Missing</span>}
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* 3. SHAP Explainability Tab */}
                {activeTab === 'shap' && (
                  <div className="space-y-6">
                    <div className="border-b border-gray-800 pb-3">
                      <h3 className="text-lg font-bold text-white flex items-center gap-2">
                        <BarChart3 className="h-5 w-5 text-clinical-400" />
                        <span>Explainable AI (SHAP) Risk Analysis</span>
                      </h3>
                      <p className="text-xs text-gray-400 mt-1">
                        SHAP (SHapley Additive exPlanations) values decompose the diagnostic documentation risk prediction, highlighting which specific elements drove the risk score.
                      </p>
                    </div>

                    <div className="space-y-5">
                      {/* SHAP Waterfall chart rendering using custom HTML bars */}
                      <div>
                        <span className="text-xs font-bold text-gray-400 uppercase tracking-wider block mb-3">
                          Documentation-Risk Contribution Breakdown
                        </span>
                        
                        <div className="space-y-3">
                          {data.explanation.contributions.map((item, idx) => {
                            const isPositive = item.value >= 0;
                            const pctValue = Math.min(100, Math.abs(item.value) * 100);
                            
                            return (
                              <div key={idx} className="space-y-1">
                                <div className="flex justify-between text-xs font-semibold">
                                  <span className="text-gray-300">{item.feature}</span>
                                  <span className={isPositive ? 'text-rose-400' : 'text-emerald-400'}>
                                    {item.impact}
                                  </span>
                                </div>
                                
                                <div className="h-3 w-full bg-gray-900 rounded-full overflow-hidden border border-gray-800 relative">
                                  {isPositive ? (
                                    <div 
                                      className="h-full bg-gradient-to-r from-rose-600 to-rose-400 rounded-full absolute"
                                      style={{ left: '50%', width: `${pctValue / 2}%` }}
                                    />
                                  ) : (
                                    <div 
                                      className="h-full bg-gradient-to-l from-emerald-600 to-emerald-400 rounded-full absolute"
                                      style={{ right: '50%', width: `${pctValue / 2}%` }}
                                    />
                                  )}
                                  <div className="absolute left-1/2 top-0 w-[1px] h-full bg-gray-600" />
                                </div>
                              </div>
                            );
                          })}
                        </div>
                        
                        <div className="flex justify-between text-[10px] text-gray-500 font-bold uppercase mt-2 px-1">
                          <span>Reduces Risk Impact (-)</span>
                          <span>Baseline Risk Anchor</span>
                          <span>Increases Risk Impact (+)</span>
                        </div>
                      </div>

                      {/* Summary explainer box */}
                      <div className="p-4 bg-gray-900/60 border border-gray-800 rounded-xl flex gap-3 text-xs text-gray-400 leading-relaxed">
                        <AlertTriangle className="h-5 w-5 text-indigo-400 shrink-0" />
                        <div>
                          <p>
                            <strong>Insight</strong>: The predicted diagnostic risk is anchored at a base rate of <strong>{Math.round(data.explanation.base_value * 100)}%</strong>. 
                            Features with red bars represent documentation omissions that elevated the clinical documentation-risk to 
                            its current level of <strong>{Math.round(data.explanation.prediction_value * 100)}%</strong>.
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* 4. AI Recommendations (LLM) */}
                {activeTab === 'llm' && (
                  <div className="space-y-4">
                    <div className="flex items-center justify-between border-b border-gray-800 pb-3">
                      <h3 className="text-lg font-bold text-white flex items-center gap-2">
                        <Sparkles className="h-5 w-5 text-clinical-400" />
                        <span>AI Documentation Recommendations</span>
                      </h3>
                      <span className="text-[10px] bg-indigo-950/60 border border-indigo-900/50 text-indigo-400 font-bold px-2 py-0.5 rounded uppercase tracking-wider">
                        LLM Engine
                      </span>
                    </div>

                    <div className="p-5 bg-gray-950/40 border border-gray-900 rounded-xl text-gray-300 text-sm font-sans leading-relaxed whitespace-pre-line prose prose-invert">
                      {data.recommendation}
                    </div>

                    <div className="p-3 bg-indigo-950/20 border border-indigo-900/30 rounded-xl text-[11px] text-gray-500 leading-snug">
                      <strong>Audit Notice</strong>: These guidelines are generated based on clinical documentation templates and missing factors predicted by the ML model. The AI recommendation engine suggests document updates and does not perform clinical diagnosis or alter the core machine learning scores.
                    </div>
                  </div>
                )}

              </div>

            </div>
          ) : (
            <div className="h-full flex flex-col items-center justify-center text-center p-8 glass-panel rounded-2xl min-h-[500px]">
              <Activity className="h-16 w-16 text-clinical-500/30 animate-pulse mb-4" />
              <h3 className="text-xl font-bold text-white mb-2">No Dictation Audit Selected</h3>
              <p className="text-gray-400 text-sm max-w-sm">
                Enter a transcription record title and clinical dictation notes on the left panel, and click "Execute Clinical AI Audit" to evaluate documentation risk.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
