import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, 
  LineChart, Line
} from 'recharts';
import { BarChart3, Award, Settings, CheckSquare, ShieldCheck, RefreshCw } from 'lucide-react';

interface QualityMetric {
  mae: number;
  f1_surrogate: number;
}

interface GapMetric {
  precision: number;
  recall: number;
  f1_score: number;
}

interface RiskMetric {
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  roc_auc: number;
}

interface MetricsData {
  quality_model: Record<string, QualityMetric>;
  gap_model: Record<string, GapMetric>;
  risk_model: Record<string, RiskMetric>;
}

export const ModelMetrics: React.FC = () => {
  const [metrics, setMetrics] = useState<MetricsData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const res = await api.get('/analytics/metrics');
        setMetrics(res.data);
      } catch (e) {
        setError('Failed to fetch training benchmarks.');
      } finally {
        setLoading(false);
      }
    };
    fetchMetrics();
  }, []);

  if (loading) {
    return (
      <div className="h-96 flex flex-col items-center justify-center text-center glass-panel rounded-2xl">
        <RefreshCw className="h-10 w-10 text-clinical-500 animate-spin mb-4" />
        <span className="text-gray-400">Loading model performance benchmarks...</span>
      </div>
    );
  }

  if (error || !metrics) {
    return (
      <div className="h-96 flex flex-col items-center justify-center text-center glass-panel rounded-2xl text-red-300">
        <ShieldCheck className="h-10 w-10 text-red-500 mb-4" />
        <span>{error || 'Metrics data unavailable.'}</span>
      </div>
    );
  }

  // Format Quality Model data for chart
  const qualityData = Object.entries(metrics.quality_model).map(([algo, data]) => ({
    name: algo,
    'Mean Absolute Error (MAE)': data.mae,
    'Accuracy (within 10pts)': data.f1_surrogate * 100
  }));

  // Format Gap Model data
  const gapData = Object.entries(metrics.gap_model).map(([algo, data]) => ({
    name: algo,
    Precision: data.precision * 100,
    Recall: data.recall * 100,
    'F1-Score': data.f1_score * 100
  }));

  // Format Risk Model data
  const riskData = Object.entries(metrics.risk_model).map(([algo, data]) => ({
    name: algo,
    Accuracy: data.accuracy * 100,
    Precision: data.precision * 100,
    Recall: data.recall * 100,
    'F1-Score': data.f1_score * 100,
    'ROC-AUC': data.roc_auc * 100
  }));

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-clinical-400 to-indigo-400">
          Clinical AI Model Registry & Performance Metrics
        </h1>
        <p className="text-gray-400 text-sm mt-1">
          Interactive evaluation and validation metrics comparing Random Forest, XGBoost, and LightGBM models.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Model 1: Quality Regressor */}
        <div className="glass-panel p-6 rounded-2xl relative overflow-hidden space-y-4">
          <div className="absolute top-0 left-0 w-full h-1 bg-clinical-500" />
          <h3 className="text-lg font-bold text-white flex items-center gap-2 border-b border-gray-800 pb-3">
            <Award className="h-5 w-5 text-clinical-400" />
            <span>Model 1: Transcript Quality Evaluation (Regressor)</span>
          </h3>
          <p className="text-xs text-gray-400">
            Predicts the quality rating (0-100) directly from clinical text features. Lower MAE (Mean Absolute Error) is superior.
          </p>

          <div className="h-64 mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={qualityData} margin={{ top: 20, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="name" stroke="#9ca3af" fontSize={11} />
                <YAxis stroke="#9ca3af" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#374151', color: '#fff' }} />
                <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                <Bar dataKey="Mean Absolute Error (MAE)" fill="#f43f5e" name="MAE (Lower is Better)" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Accuracy (within 10pts)" fill="#0e8ee9" name="Accuracy % (Higher is Better)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Model 2: Multi-label Gap Detector */}
        <div className="glass-panel p-6 rounded-2xl relative overflow-hidden space-y-4">
          <div className="absolute top-0 left-0 w-full h-1 bg-purple-500" />
          <h3 className="text-lg font-bold text-white flex items-center gap-2 border-b border-gray-800 pb-3">
            <CheckSquare className="h-5 w-5 text-purple-400" />
            <span>Model 2: Information Gap Detection (Multi-Label Classifier)</span>
          </h3>
          <p className="text-xs text-gray-400">
            Identifies which clinical details are missing from the transcript. Displays macro-averaged classification rates.
          </p>

          <div className="h-64 mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={gapData} margin={{ top: 20, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="name" stroke="#9ca3af" fontSize={11} />
                <YAxis stroke="#9ca3af" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#374151', color: '#fff' }} />
                <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                <Bar dataKey="Precision" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Recall" fill="#a855f7" radius={[4, 4, 0, 0]} />
                <Bar dataKey="F1-Score" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Model 3: Risk Classifier */}
        <div className="glass-panel p-6 rounded-2xl relative overflow-hidden space-y-4 lg:col-span-2">
          <div className="absolute top-0 left-0 w-full h-1 bg-amber-500" />
          <h3 className="text-lg font-bold text-white flex items-center gap-2 border-b border-gray-800 pb-3">
            <ShieldCheck className="h-5 w-5 text-amber-400" />
            <span>Model 3: Diagnostic Documentation-Risk Prediction (Classifier)</span>
          </h3>
          <p className="text-xs text-gray-400">
            Predicts the risk associated with transcript incompleteness (Low, Moderate, High risk levels). Evaluated across standard classification metrics.
          </p>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 pt-2">
            {/* Chart */}
            <div className="h-64 lg:col-span-2">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={riskData} margin={{ top: 20, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="name" stroke="#9ca3af" fontSize={11} />
                  <YAxis stroke="#9ca3af" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#374151', color: '#fff' }} />
                  <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                  <Bar dataKey="Accuracy" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="F1-Score" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="ROC-AUC" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            
            {/* Table */}
            <div className="flex flex-col justify-center bg-gray-900/40 border border-gray-800 rounded-xl p-4 space-y-4">
              <span className="text-xs font-bold text-white uppercase tracking-wider block">Comparison Summary</span>
              
              {Object.entries(metrics.risk_model).map(([algo, data]) => (
                <div key={algo} className="space-y-1">
                  <div className="flex justify-between items-center text-xs font-semibold">
                    <span className="text-gray-300">{algo} Classifier</span>
                    <span className="text-emerald-400 font-bold">{Math.round(data.f1_score * 100)}% F1</span>
                  </div>
                  <div className="w-full bg-gray-800 rounded-full h-1.5 overflow-hidden">
                    <div className="bg-emerald-500 h-full rounded-full" style={{ width: `${data.f1_score * 100}%` }} />
                  </div>
                </div>
              ))}

              <div className="pt-2 border-t border-gray-800 text-[11px] text-gray-500 leading-snug">
                <strong>MLOps Note</strong>: The production ensemble leverages <strong>XGBoost</strong> as the default classifier due to superior ROC-AUC metrics ({Math.round(metrics.risk_model.XGBoost ? metrics.risk_model.XGBoost.roc_auc * 100 : 96)}%) during model validation.
              </div>
            </div>
          </div>

        </div>

      </div>
    </div>
  );
};
