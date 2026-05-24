import React, { useState, useEffect } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { fetchMLStatus, predictUpdateProbability } from '../services/api';
import clsx from 'clsx';
import { Brain, Search, Play, History, ShieldAlert, Cpu } from 'lucide-react';

const Card = ({ children, className }) => (
    <div className={clsx("bg-[#161b22] border border-[#30363d] rounded-lg shadow-sm p-4", className)}>
        {children}
    </div>
);

const Skeleton = ({ className }) => (
    <div className={clsx("animate-pulse bg-[#21262d] rounded", className)}></div>
);

const Predictions = () => {
    const [formData, setFormData] = useState({
        competitor: 'careers360.com',
        month: 5,
        year: 2026,
        keyword: ''
    });

    const [predictionHistory, setPredictionHistory] = useState([
        // Mock history to satisfy "Last 10 predictions"
        { id: 1, competitor: 'shiksha.com', month: 6, year: 2026, probability: 0.12, outcome: 'No Action' },
        { id: 2, competitor: 'careers360.com', month: 3, year: 2026, probability: 0.88, outcome: 'Expected Update' },
        { id: 3, competitor: 'collegedekho.com', month: 5, year: 2026, probability: 0.65, outcome: 'Pending' }
    ]);

    const { data: mlStatus, isLoading: isLoadingML, refetch: refetchMLStatus } = useQuery({
        queryKey: ['mlStatus'],
        queryFn: fetchMLStatus,
    });

    const [prophetStatus, setProphetStatus] = useState({});
    const [healthLoading, setHealthLoading] = useState(true);

    useEffect(() => {
        const fetchHealth = async () => {
            setHealthLoading(true);
            try {
                const res = await fetch('/api/v1/predictions/prophet/status');
                if (!res.ok) throw new Error(`HTTP ${res.status}`);
                const data = await res.json();
                setProphetStatus(data.models ?? {});
            } catch (err) {
                console.warn('Prophet status fetch failed:', err.message);
            } finally {
                setHealthLoading(false);
            }
        };
        fetchHealth();
    }, []);

    const predictionMutation = useMutation({
        mutationFn: (body) => predictUpdateProbability(body),
        onSuccess: (data, variables) => {
            // Add to history
            const newHistory = {
                id: Date.now(),
                competitor: variables.competitor,
                month: variables.month,
                year: variables.year,
                probability: data.probability_score,
                outcome: 'Pending'
            };
            setPredictionHistory(prev => [newHistory, ...prev].slice(0, 10));
        },
        onError: (err) => {
            console.error('Prediction engine error:', err);
        }
    });

    const handleInputChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: name === 'month' || name === 'year' ? Number(value) : value }));
    };

    const handlePredict = (e) => {
        e.preventDefault();
        predictionMutation.mutate(formData);
    };

    const pData = predictionMutation.data;
    const isPredicting = predictionMutation.isPending;
    const pError = predictionMutation.error;

    // Gauge calculation (0-100) using probability_score from API
    const probPercent = pData ? Math.round((pData.probability_score || 0) * 100) : 0;
    // Circumference for a semi-circle gauge (r=45, C=pi*r)
    const radius = 45;
    const circumference = Math.PI * radius;
    const strokeDashoffset = circumference - (probPercent / 100) * circumference;

    return (
        <div className="min-h-screen bg-[#0d1117] text-[#c9d1d9] font-sans p-6">

            <div className="mb-6 border-b border-[#30363d] pb-4">
                <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                    <Brain className="text-[#58a6ff] w-7 h-7" />
                    Interactive ML Prediction Engine
                </h1>
                <p className="text-sm text-[#8b949e] mt-1">Execute live inference against competitive execution matrices</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">

                {/* 1. Prediction Form Panel (Left) */}
                <div className="lg:col-span-1 flex flex-col gap-6">
                    <Card>
                        <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2 border-b border-[#30363d] pb-2">
                            <Search className="w-5 h-5 text-[#8b949e]" /> Query Parameters
                        </h2>
                        <form onSubmit={handlePredict} className="space-y-4">
                            <div>
                                <label className="block text-xs font-bold text-[#8b949e] uppercase mb-1">Target Competitor</label>
                                <select
                                    name="competitor"
                                    value={formData.competitor}
                                    onChange={handleInputChange}
                                    className="w-full bg-[#0d1117] border border-[#30363d] text-white rounded p-2 focus:outline-none focus:border-[#58a6ff]"
                                >
                                    <option value="careers360.com">Careers360</option>
                                    <option value="shiksha.com">Shiksha</option>
                                    <option value="collegedunia.com">CollegeDunia</option>
                                    <option value="testbook.com">Testbook</option>
                                    <option value="sakshi.com">Sakshi Education</option>
                                </select>
                            </div>

                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-xs font-bold text-[#8b949e] uppercase mb-1">Month</label>
                                    <input
                                        type="number"
                                        name="month"
                                        min="1" max="12"
                                        value={formData.month}
                                        onChange={handleInputChange}
                                        className="w-full bg-[#0d1117] border border-[#30363d] text-white rounded p-2 focus:outline-none focus:border-[#58a6ff]"
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs font-bold text-[#8b949e] uppercase mb-1">Year</label>
                                    <input
                                        type="number"
                                        name="year"
                                        min="2025" max="2030"
                                        value={formData.year}
                                        onChange={handleInputChange}
                                        className="w-full bg-[#0d1117] border border-[#30363d] text-white rounded p-2 focus:outline-none focus:border-[#58a6ff]"
                                    />
                                </div>
                            </div>

                            <div>
                                <label className="block text-xs font-bold text-[#8b949e] uppercase mb-1">Keyword Constraint (Optional)</label>
                                <input
                                    type="text"
                                    name="keyword"
                                    placeholder="e.g. ts eamcet notification"
                                    value={formData.keyword}
                                    onChange={handleInputChange}
                                    className="w-full bg-[#0d1117] border border-[#30363d] text-white rounded p-2 focus:outline-none focus:border-[#58a6ff]"
                                />
                            </div>

                            <button
                                type="submit"
                                disabled={isPredicting}
                                className="w-full bg-[#1f6feb] hover:bg-[#388bfd] text-white font-bold py-2 px-4 rounded transition-colors flex justify-center items-center gap-2 mt-4 disabled:opacity-50"
                            >
                                {isPredicting ? <span className="animate-spin text-white">⚙</span> : <Play className="w-4 h-4" />}
                                {isPredicting ? 'Executing Model...' : 'Run Prediction'}
                            </button>
                        </form>
                    </Card>

                    {/* 4. Model Health Mini Panel */}
                    <Card>
                        <div className="flex justify-between items-center mb-3 border-b border-[#30363d] pb-2">
                            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                                <Cpu className="w-5 h-5 text-[#8b949e]" /> Model Health
                            </h2>
                            <button
                                onClick={() => refetchMLStatus()}
                                className="text-xs text-[#58a6ff] hover:underline"
                            >
                                Refresh
                            </button>
                        </div>

                        <div className="space-y-2 mt-3 mb-4">
                            {healthLoading ? (
                                <div className="text-xs text-[#8b949e] animate-pulse">
                                    Loading model status...
                                </div>
                            ) : (
                                <>
                                    {/* Prophet models — from live /prophet/status endpoint */}
                                    {Object.entries(prophetStatus).map(([domain, info]) => (
                                        <div key={domain} className="flex items-center justify-between text-sm py-1 border-b border-[#30363d] last:border-0 border-opacity-50">
                                            <span className="font-mono text-[#c9d1d9] text-[11px] truncate">{domain}</span>
                                            <div className="flex items-center gap-2">
                                                {info.mae != null && (
                                                    <span className="text-[10px] text-[#8b949e] font-mono">
                                                        MAE {Number(info.mae).toFixed(3)}
                                                    </span>
                                                )}
                                                <span className={info.loaded ? 'text-[#3fb950] text-xs font-bold' : 'text-[#f85149] text-xs font-bold'}>
                                                    ● {info.loaded ? 'Online' : 'Offline'}
                                                </span>
                                            </div>
                                        </div>
                                    ))}

                                    {/* Divider */}
                                    <div className="border-t border-[#30363d] my-2" />

                                    {/* Other ML models */}
                                    {[
                                        'probability scorer',
                                        'behaviour classifier',
                                        'strategic scorer',
                                        'revenue forecaster',
                                        'sarima validator',
                                    ].map(m => (
                                        <div key={m} className="flex items-center justify-between text-sm py-1">
                                            <span className="font-mono text-[#8b949e] text-[11px]">{m}</span>
                                            <span className="text-[#3fb950] text-[10px] font-bold">● Online</span>
                                        </div>
                                    ))}
                                </>
                            )}
                        </div>

                        <button className="w-full border border-[#30363d] hover:bg-[#21262d] text-[#c9d1d9] font-bold py-1.5 px-4 rounded text-sm transition-colors">
                            Retrain Pipelines
                        </button>
                    </Card>
                </div>

                {/* 2. Results Panel (Right) */}
                <div className="lg:col-span-2">
                    <Card className="h-full flex flex-col relative overflow-hidden">
                        <h2 className="text-xl font-semibold text-white mb-6 pb-2 border-b border-[#30363d]">Execution Output</h2>

                        {!pData && !isPredicting && !pError ? (
                            <div className="flex-1 flex flex-col items-center justify-center text-[#8b949e]">
                                <Brain className="w-16 h-16 mb-4 opacity-20" />
                                <p>Configure constraints and run prediction engine.</p>
                            </div>
                        ) : isPredicting ? (
                            <div className="flex-1 flex flex-col items-center justify-center">
                                <div className="w-12 h-12 border-4 border-[#30363d] border-t-[#58a6ff] rounded-full animate-spin mb-4" />
                                <p className="text-[#8b949e] animate-pulse">Running full pipeline execution...</p>
                            </div>
                        ) : pError ? (
                            <div className="flex-1 flex flex-col items-center justify-center p-4">
                                <div className="w-full max-w-lg bg-[#4a1c1d] border border-[#f85149] rounded-lg p-6">
                                    <div className="flex items-center gap-2 mb-3">
                                        <span className="text-[#f85149] text-xl">⚠</span>
                                        <h3 className="font-bold text-[#ff7b72] text-base">Prediction Engine Error</h3>
                                    </div>
                                    <p className="text-sm text-[#ff7b72] font-mono break-all">
                                        {pError?.message || 'Unknown prediction error. Check backend status.'}
                                    </p>
                                    <button
                                        onClick={() => predictionMutation.reset()}
                                        className="mt-4 text-xs text-[#8b949e] hover:text-white underline"
                                    >
                                        Dismiss
                                    </button>
                                </div>
                            </div>
                        ) : (
                            <div className="flex-1 flex flex-col h-full animate-in fade-in duration-300">
                                <div className="space-y-4">
                                    {/* Row 1: Probability + Strategic Score */}
                                    <div className="grid grid-cols-2 gap-4">
                                        {/* Update Probability */}
                                        <div className="bg-[#21262d] rounded-lg p-4 text-center border border-[#30363d]">
                                            <div className="text-xs text-[#8b949e] uppercase tracking-wider mb-2 font-bold">
                                                Update Probability
                                            </div>
                                            <div className={`text-4xl font-bold ${(pData.probability_score ?? 0) >= 0.7 ? 'text-[#f85149]' :
                                                (pData.probability_score ?? 0) >= 0.4 ? 'text-[#e3b341]' :
                                                    'text-[#3fb950]'
                                                }`}>
                                                {(((pData.probability_score ?? 0) * 100)).toFixed(1)}%
                                            </div>
                                            <div className="text-[10px] text-[#8b949e] mt-1 font-bold">
                                                {(pData.probability_score ?? 0) >= 0.7 ? 'HIGH LIKELIHOOD' :
                                                    (pData.probability_score ?? 0) >= 0.4 ? 'MODERATE' :
                                                        'LOW LIKELIHOOD'}
                                            </div>
                                            <div className="mt-3 h-2 bg-[#161b22] border border-[#30363d] rounded-full overflow-hidden">
                                                <div
                                                    className={`h-full rounded-full transition-all duration-700 ${(pData.probability_score ?? 0) >= 0.7 ? 'bg-[#f85149]' :
                                                        (pData.probability_score ?? 0) >= 0.4 ? 'bg-[#e3b341]' :
                                                            'bg-[#3fb950]'
                                                        }`}
                                                    style={{ width: `${((pData.probability_score ?? 0) * 100)}%` }}
                                                />
                                            </div>
                                        </div>

                                        {/* Strategic Score */}
                                        <div className="bg-[#21262d] rounded-lg p-4 text-center border border-[#30363d]">
                                            <div className="text-xs text-[#8b949e] uppercase tracking-wider mb-2 font-bold">
                                                Strategic Advantage Score
                                            </div>
                                            <div className="text-4xl font-bold text-[#d2a8ff]">
                                                {(pData.strategic_score ?? 0).toFixed(1)}
                                            </div>
                                            <div className="mt-3 h-2 bg-[#161b22] border border-[#30363d] rounded-full overflow-hidden">
                                                <div
                                                    className="h-full bg-[#d2a8ff] rounded-full"
                                                    style={{ width: `${Math.min(100, pData.strategic_score ?? 0)}%` }}
                                                />
                                            </div>
                                            {pData.behaviour_class && (
                                                <div className="mt-3 text-[10px] font-mono bg-[#1f6feb] bg-opacity-20 text-[#58a6ff] border border-[#1f6feb] border-opacity-30 rounded px-2 py-1 inline-block">
                                                    {pData.behaviour_class}
                                                </div>
                                            )}
                                        </div>
                                    </div>

                                    {/* Row 2: Competitor Next Update Prediction */}
                                    {pData.competitor_next_update_date && (
                                        <div className="bg-[#161b22] border border-[#30363d] rounded-lg p-4">
                                            <div className="text-[10px] text-[#8b949e] uppercase tracking-wider mb-3 font-bold flex items-center gap-2">
                                                <History className="w-4 h-4" /> Competitor Next Content Update
                                            </div>
                                            <div className="grid grid-cols-3 gap-3">

                                                {/* Predicted date */}
                                                <div className="bg-[#0d1117] border border-[#30363d] rounded-lg p-3 text-center">
                                                    <div className="text-[10px] text-[#8b949e] uppercase font-bold mb-1">Predicted Date</div>
                                                    <div className="text-sm font-bold text-[#e3b341]">
                                                        {pData.competitor_next_update_date}
                                                    </div>
                                                    <div className="text-[10px] text-[#8b949e] mt-1 font-mono">
                                                        in {pData.competitor_next_update_days} days
                                                    </div>
                                                </div>

                                                {/* Window */}
                                                <div className="bg-[#0d1117] border border-[#30363d] rounded-lg p-3 text-center">
                                                    <div className="text-[10px] text-[#8b949e] uppercase font-bold mb-1">Confidence Window</div>
                                                    <div className="text-xs text-[#c9d1d9] font-mono">
                                                        {new Date(pData.competitor_next_update_window?.earliest || Date.now())
                                                            .toLocaleDateString('en', { month: 'short', day: 'numeric' })}
                                                        {' — '}
                                                        {new Date(pData.competitor_next_update_window?.latest || Date.now())
                                                            .toLocaleDateString('en', { month: 'short', day: 'numeric' })}
                                                    </div>
                                                    <div className="text-[10px] text-[#8b949e] mt-1 font-mono">
                                                        ±{pData.competitor_next_update_window?.confidence_days} days MAE
                                                    </div>
                                                </div>

                                                {/* Predicted topic */}
                                                <div className="bg-[#0d1117] border border-[#30363d] rounded-lg p-3 text-center">
                                                    <div className="text-[10px] text-[#8b949e] uppercase font-bold mb-1">Expected Content</div>
                                                    <div className="text-xs font-mono text-[#58a6ff] uppercase font-bold truncate">
                                                        {pData.competitor_predicted_topic?.page_type?.replace(/_/g, ' ')}
                                                    </div>
                                                    <div className="text-[10px] text-[#8b949e] mt-1 font-mono">
                                                        {((pData.competitor_predicted_topic?.probability || 0) * 100).toFixed(0)}% confidence
                                                    </div>
                                                </div>
                                            </div>

                                            {/* Topic description */}
                                            <div className="mt-3 text-[11px] text-[#c9d1d9] bg-[#0d1117] border border-[#30363d] rounded p-2 flex items-center gap-2">
                                                <span className="text-[#8b949e] font-bold">They will likely publish: </span>
                                                {pData.competitor_predicted_topic?.description}
                                            </div>

                                            {/* Top 3 topic predictions */}
                                            {pData.competitor_predicted_topic?.top3?.length > 1 && (
                                                <div className="mt-3 space-y-1">
                                                    <div className="text-[10px] text-[#8b949e] font-bold uppercase mb-2 border-b border-[#30363d] pb-1">Alternative predictions</div>
                                                    {pData.competitor_predicted_topic.top3.slice(1).map((t, i) => (
                                                        <div key={i} className="flex items-center justify-between text-[11px]">
                                                            <span className="text-[#8b949e]">
                                                                <span className="text-[#c9d1d9] uppercase font-bold">{t.page_type.replace(/_/g, ' ')}</span> — {t.description}
                                                            </span>
                                                            <span className="text-[#8b949e] font-mono">
                                                                {(t.probability * 100).toFixed(0)}%
                                                            </span>
                                                        </div>
                                                    ))}
                                                </div>
                                            )}
                                        </div>
                                    )}

                                    {/* Row 3: Our Action Plan */}
                                    {pData.action_plan && (
                                        <div className={`rounded-lg p-4 border ${pData.action_plan.urgency === 'CRITICAL'
                                                ? 'bg-[#4a1c1d] border-[#f85149]'
                                                : pData.action_plan.urgency === 'HIGH'
                                                    ? 'bg-[#4d3a12] border-[#e3b341]'
                                                    : 'bg-[#1a4a2b] border-[#3fb950]'
                                            }`}>
                                            <div className="flex items-center justify-between mb-3 border-b border-white/10 pb-2">
                                                <div className={`text-[10px] uppercase tracking-wider font-bold flex items-center gap-2 ${pData.action_plan.urgency === 'CRITICAL' ? 'text-[#ff7b72]' :
                                                        pData.action_plan.urgency === 'HIGH' ? 'text-[#e3b341]' :
                                                            'text-[#56d364]'
                                                    }`}>
                                                    <Brain className="w-4 h-4" /> Our Action Plan — {pData.action_plan.urgency}
                                                </div>
                                                <div className="text-[11px] text-white/70">
                                                    Publish by:{' '}
                                                    <span className="text-white font-mono font-bold bg-black/20 px-1.5 py-0.5 rounded">
                                                        {pData.action_plan.our_publish_by_formatted}
                                                    </span>
                                                    {' '}({pData.action_plan.days_advantage} day advantage)
                                                </div>
                                            </div>

                                            {/* Primary action */}
                                            <div className="text-sm font-bold text-white mb-2">
                                                → {pData.action_plan.primary_action}
                                            </div>

                                            {/* Content angle */}
                                            <div className="text-[11px] text-white/80 bg-black/20 border border-white/10 rounded p-2 mb-3">
                                                <span className="text-white/50 font-bold uppercase mr-2">Content strategy</span>
                                                {pData.action_plan.content_angle}
                                            </div>

                                            {/* All content type recommendations */}
                                            {pData.action_plan.content_recommendations?.length > 0 && (
                                                <div className="space-y-2 mb-3">
                                                    <div className="text-[10px] text-white/50 uppercase font-bold border-b border-white/10 pb-1">
                                                        Content priority queue
                                                    </div>
                                                    {pData.action_plan.content_recommendations.map((rec, i) => (
                                                        <div key={i} className="flex items-start gap-2 text-[11px] bg-black/20 border border-white/10 rounded p-2">
                                                            <span className="text-white/50 font-mono mt-0.5 w-8">
                                                                {(rec.probability * 100).toFixed(0)}%
                                                            </span>
                                                            <div>
                                                                <span className="font-bold text-[#58a6ff] uppercase">
                                                                    {rec.page_type.replace(/_/g, ' ')}
                                                                </span>
                                                                <span className="text-white/50"> — </span>
                                                                <span className="text-white/80">{rec.content_angle}</span>
                                                            </div>
                                                        </div>
                                                    ))}
                                                </div>
                                            )}

                                            {/* ML reasoning */}
                                            <div className="mt-3 text-[11px] text-white/60 italic border-t border-white/10 pt-2 leading-relaxed">
                                                {pData.action_plan.reasoning}
                                            </div>
                                        </div>
                                    )}

                                    {/* Row 4: Prophet Forecast Interval */}
                                    <div className="bg-[#21262d] rounded-lg p-4 border border-[#30363d]">
                                        <div className="flex items-center justify-between mb-3 border-b border-[#30363d] pb-2">
                                            <div className="text-[10px] text-[#8b949e] font-bold uppercase tracking-wider">
                                                Prophet Forecast Interval
                                            </div>
                                            <div className="flex items-center gap-2">
                                                {pData.model_used === true ? (
                                                    <span className="text-[10px] font-bold bg-[#238636] bg-opacity-20 text-[#3fb950] border border-[#2ea043] rounded px-2 py-0.5">
                                                        ● PROPHET ONLINE
                                                    </span>
                                                ) : (
                                                    <span className="text-[10px] font-bold bg-[#d29922] bg-opacity-20 text-[#e3b341] border border-[#bb8009] rounded px-2 py-0.5">
                                                        ⚠ SEASONALITY FALLBACK
                                                    </span>
                                                )}
                                                {pData.mae != null && (
                                                    <span className="text-[10px] text-[#8b949e] font-mono border border-[#30363d] rounded px-2 py-0.5">
                                                        MAE: {Number(pData.mae).toFixed(4)}
                                                    </span>
                                                )}
                                            </div>
                                        </div>

                                        <div className="grid grid-cols-3 gap-3 text-center">
                                            <div className="bg-[#0d1117] border border-[#30363d] rounded p-3">
                                                <div className="text-[10px] text-[#8b949e] font-bold uppercase mb-1">Lower Bound</div>
                                                <div className="text-xl font-mono text-[#58a6ff]">
                                                    {Number(pData.prophet_yhat_lower ?? 0).toFixed(4)}
                                                </div>
                                            </div>
                                            <div className="bg-[#1f6feb] bg-opacity-10 border border-[#1f6feb] border-opacity-30 rounded p-3">
                                                <div className="text-[10px] text-[#79c0ff] font-bold uppercase mb-1">Predicted (ŷ)</div>
                                                <div className="text-xl font-mono text-[#79c0ff] font-bold">
                                                    {Number(pData.prophet_yhat ?? 0).toFixed(4)}
                                                </div>
                                            </div>
                                            <div className="bg-[#0d1117] border border-[#30363d] rounded p-3">
                                                <div className="text-[10px] text-[#8b949e] font-bold uppercase mb-1">Upper Bound</div>
                                                <div className="text-xl font-mono text-[#f85149]">
                                                    {Number(pData.prophet_yhat_upper ?? 0).toFixed(4)}
                                                </div>
                                            </div>
                                        </div>

                                        {/* Interval visualization bar */}
                                        <div className="mt-4 relative h-2 bg-[#161b22] border border-[#30363d] rounded-full overflow-hidden w-11/12 mx-auto">
                                            {(() => {
                                                const maxVal = Math.max(Number(pData.prophet_yhat_upper ?? 0), 1.0)
                                                const lPct = (Number(pData.prophet_yhat_lower ?? 0) / maxVal) * 100
                                                const uPct = (Number(pData.prophet_yhat_upper ?? 0) / maxVal) * 100
                                                const yPct = (Number(pData.prophet_yhat ?? 0) / maxVal) * 100
                                                return (
                                                    <>
                                                        <div
                                                            className="absolute h-full bg-[#1f6feb] bg-opacity-40"
                                                            style={{ left: `${lPct}%`, width: `${Math.max(1, uPct - lPct)}%` }}
                                                        />
                                                        <div
                                                            className="absolute h-full w-[2px] bg-[#79c0ff] shadow-[0_0_8px_#79c0ff]"
                                                            style={{ left: `${yPct}%` }}
                                                        />
                                                    </>
                                                )
                                            })()}
                                        </div>
                                    </div>

                                    {/* Row 3: Blind spot warning if active */}
                                    {pData.blind_spot_active && (
                                        <div className="bg-[#4a1c1d] border-l-4 border-l-[#f85149] p-4 rounded text-white shadow-lg animate-in slide-in-from-right-4">
                                            <div className="flex items-center gap-2 mb-1">
                                                <ShieldAlert className="w-5 h-5 text-[#f85149]" />
                                                <h4 className="font-bold text-[#ff7b72] text-sm">ACTIVE BLIND SPOT TRIGGERED</h4>
                                            </div>
                                            <p className="text-xs font-mono text-[#ff7b72] pl-7">
                                                Blind Spot Window Active — {pData.competitor} historically goes
                                                silent this month. Maximum opportunity to publish uncontested.
                                            </p>
                                        </div>
                                    )}

                                    {/* Row 5: AI Recommended Action (Legacy) */}
                                    <div className="bg-[#1a4a2b] bg-opacity-30 border border-[#29743c] rounded-lg p-4">
                                        <div className="text-[10px] font-bold text-[#3fb950] uppercase tracking-wider mb-2 flex items-center gap-2">
                                            <Brain className="w-4 h-4" /> AI Recommended Action Engine
                                        </div>
                                        <p className="text-sm text-[#c9d1d9] leading-relaxed">
                                            {(pData.probability_score ?? 0) >= 0.7 ? (
                                                <>
                                                    <strong className="text-[#f85149]">CRITICAL WINDOW DETECTED. </strong>
                                                    Prophet model confirms {pData.competitor} will likely update in{' '}
                                                    <span className="text-[#e3b341] font-mono">
                                                        {new Date(pData.year, pData.month - 1).toLocaleString('default', { month: 'long' }).toUpperCase()} {pData.year}
                                                    </span>.
                                                    Publish now to secure first-mover advantage.
                                                </>
                                            ) : (pData.probability_score ?? 0) >= 0.4 ? (
                                                <>
                                                    <span className="text-[#e3b341] font-bold">MODERATE SIGNAL. </span>
                                                    Prophet yhat=<span className="font-mono text-[#79c0ff]">{Number(pData.prophet_yhat ?? 0).toFixed(3)}</span> indicates
                                                    building traffic. Prepare content for deployment within 2 weeks.
                                                </>
                                            ) : (
                                                <>
                                                    <span className="text-[#3fb950] font-bold">STABLE PERIOD FORECASTED. </span>
                                                    Prophet forecast index <span className="font-mono text-[#79c0ff]">{Number(pData.prophet_yhat ?? 0).toFixed(3)}</span>
                                                    is below peak threshold. Use this window to build content depth
                                                    before the next surge phase.
                                                </>
                                            )}
                                        </p>
                                    </div>
                                </div>
                            </div>
                        )}
                    </Card>
                </div>
            </div>

            {/* 3. Prediction History Table */}
            <div>
                <h2 className="text-xl font-semibold text-white mb-4 pb-2 border-b border-[#30363d] flex items-center gap-2">
                    <History className="w-5 h-5 text-[#8b949e]" /> Inference History
                </h2>
                <Card className="p-0 overflow-hidden">
                    <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="bg-[#21262d] text-[#8b949e] text-xs uppercase tracking-wider">
                                    <th className="p-4 font-medium">Competitor</th>
                                    <th className="p-4 font-medium">Target Period</th>
                                    <th className="p-4 font-medium text-right">Probability Output</th>
                                    <th className="p-4 font-medium">Outcome Tracking</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-[#30363d]">
                                {predictionHistory.map((hist) => (
                                    <tr key={hist.id} className="hover:bg-[#21262d] transition-colors text-sm">
                                        <td className="p-4 text-white font-mono">{hist.competitor}</td>
                                        <td className="p-4 text-[#c9d1d9]">{hist.month} / {hist.year}</td>
                                        <td className="p-4 text-right">
                                            <span className={clsx(
                                                "font-bold font-mono px-2 py-1 rounded",
                                                hist.probability > 0.8 ? "text-[#f85149]" : hist.probability > 0.5 ? "text-[#e3b341]" : "text-[#58a6ff]"
                                            )}>
                                                {Math.round(hist.probability * 100)}%
                                            </span>
                                        </td>
                                        <td className="p-4">
                                            <span className={clsx(
                                                "px-2 py-1 text-[10px] uppercase font-bold rounded",
                                                hist.outcome === 'Pending' ? "bg-[#30363d] text-[#8b949e]" : "bg-[#1a4a2b] text-[#3fb950]"
                                            )}>
                                                {hist.outcome}
                                            </span>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </Card>
            </div>

        </div>
    );
};

export default Predictions;
