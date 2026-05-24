import React, { useState, useEffect } from 'react';
import { generateAiRecommendation, fetchAiHistory } from '../services/api';
import clsx from 'clsx';
import { Brain, AlertCircle, Loader2, Target, TrendingUp, DollarSign, Activity, ChevronRight, Info } from 'lucide-react';

const Card = ({ children, className }) => (
    <div className={clsx("bg-[#161b22] border border-[#30363d] rounded-lg shadow-sm p-4", className)}>
        {children}
    </div>
);

// Always-visible explanation box shown below a metric
const ExplainBox = ({ color = "#8b949e", children }) => (
    <div
        className="mt-3 rounded-md px-3 py-2 flex gap-2 items-start text-xs leading-relaxed"
        style={{ background: `${color}12`, borderLeft: `3px solid ${color}` }}
    >
        <Info className="w-3.5 h-3.5 mt-0.5 shrink-0" style={{ color }} />
        <span style={{ color: "#c9d1d9" }}>{children}</span>
    </div>
);

// Metric card with value + explanation panel
const MetricCard = ({ icon: Icon, iconColor, label, value, explanation }) => (
    <Card className="flex flex-col py-4">
        <div className="flex flex-col items-center justify-center text-center flex-1">
            <Icon className="w-6 h-6 mb-2" style={{ color: iconColor }} />
            <h3 className="text-[10px] font-bold text-[#8b949e] uppercase tracking-wider mb-1">{label}</h3>
            <p className="text-2xl font-bold" style={{ color: iconColor === "#58a6ff" ? "white" : iconColor }}>
                {value}
            </p>
        </div>
        <ExplainBox color={iconColor}>{explanation}</ExplainBox>
    </Card>
);

const AiRecommendations = () => {
    const [formData, setFormData] = useState({
        domain: 'collegedunia.com',
        page_type: 'result_page',
        keyword: '',
        trend_score: 0.5,
        competition: 0.5,
        content_gap: 0.5
    });

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);
    const [result, setResult] = useState(null);
    const [history, setHistory] = useState([]);

    useEffect(() => { loadHistory(); }, []);

    const loadHistory = async () => {
        try {
            const response = await fetchAiHistory();
            setHistory(Array.isArray(response) ? response : (response.data || []));
        } catch (err) {
            console.error("Failed to load AI history", err);
        }
    };

    const handleChange = (e) => {
        const { name, value, type } = e.target;
        setFormData({ ...formData, [name]: type === 'number' ? Number(value) : value });
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError(null);
        try {
            const response = await generateAiRecommendation(formData);
            setResult(response);
            loadHistory();
        } catch (err) {
            setError("Unable to generate AI recommendation. Please try again.");
            console.error("Prediction error:", err);
        }
        setLoading(false);
    };

    const formatNumber = (num) => new Intl.NumberFormat().format(num);

    const recommendationText = result
        ? `Publish "${result.competitor_predicted_topic?.description || 'topic'}" before ${result.competitor_next_update_date || 'date'} to capture search traffic.`
        : "";

    // Dynamic explanation text based on result values
    const trafficExplanation = result
        ? `Predicted traffic index of ${result.predicted_traffic_index} is derived from a weighted blend of Prophet seasonality forecast (60%) and SARIMA trend validation (40%). ${result.predicted_traffic_index > 0.5 ? "Above 0.5 indicates a strong seasonal traffic surge expected." : result.predicted_traffic_index > 0.2 ? "Moderate traffic expected — typical for pre-exam buildup phase." : "Low index reflects off-peak seasonal position; publishing now builds authority ahead of the surge."}`
        : "";

    const confidenceExplanation = result
        ? `The ${result.confidence_score}% confidence score is output by a calibrated probability classifier trained on historical competitor update patterns. ${result.confidence_score >= 80 ? "High confidence — the model has strong signal for this domain and page type." : result.confidence_score >= 60 ? "Moderate confidence — prediction is reliable but external factors may affect outcome." : "Lower confidence — limited historical signal for this combination; treat as a directional estimate."}`
        : "";

    const revenueExplanation = result
        ? `Revenue potential is estimated by the revenue forecaster model using page type, competition level, and content gap score as inputs. ${result.revenue > 0 ? `₹${formatNumber(result.revenue)} reflects the projected monetisable traffic value if content is published by the recommended date.` : "Revenue model returned zero — this typically occurs when the competition and content gap scores are both at default (0.5). Adjust these inputs for a more accurate estimate."}`
        : "";

    const strategicExplanation = result
        ? `The strategic score is produced by the strategic scorer model, combining tier classification, opportunity forecasting, and competitor blind-spot analysis. ${result.strategic_score > 0 ? `A score of ${result.strategic_score} places this opportunity in the ${result.strategic_score >= 70 ? "high-priority" : result.strategic_score >= 40 ? "medium-priority" : "low-priority"} action tier.` : "Score is 0 when the input feature vector lacks enough distinguishing signals — try adjusting trend score and competition values away from 0.5 defaults."}`
        : "";

    const competitorExplanation = result
        ? `The competitor update date (${result.competitor_next_update_date || 'N/A'}) is predicted by the next_update_date model using ${result.competitor || formData.domain}'s historical publishing cadence and seasonal patterns. Publishing your content before this date creates a window to rank ahead of their update.`
        : "";

    const actionExplanation = result
        ? `This publish date (${result.publish_date || 'N/A'}) is computed as today + the number of days predicted by the update model for optimal ranking lead time. The recommended topic is selected by the content topic model from your keyword and page type context.`
        : "";

    const strategyExplanation = result
        ? `This recommendation synthesises all model outputs: traffic index, competitor timing, and seasonal phase (currently ${formData.trend_score > 0.6 ? "high" : "moderate"} trend activity). Acting on it before the competitor publish date maximises the chance of ranking above ${result.competitor || formData.domain} during the upcoming exam season peak.`
        : "";

    return (
        <div className="min-h-screen bg-[#0d1117] text-[#c9d1d9] font-sans p-6">
            {/* Header */}
            <div className="mb-6 border-b border-[#30363d] pb-4">
                <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                    <Brain className="w-8 h-8 text-[#d2a8ff]" />
                    AI SEO Recommendation Engine
                </h1>
                <p className="text-sm text-[#8b949e] mt-1">
                    Generate content strategies using machine learning predictions.
                </p>
            </div>

            {/* Error Banner */}
            {error && (
                <div className="mb-6 bg-[#f85149]/10 border border-[#f85149] text-[#f85149] px-4 py-3 rounded-md flex items-center gap-2">
                    <AlertCircle className="w-5 h-5 flex-shrink-0" />
                    <span>{error}</span>
                </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                {/* Left Column: Form */}
                <div className="lg:col-span-1">
                    <Card>
                        <h2 className="text-lg font-semibold text-white mb-4">Input Parameters</h2>
                        <form onSubmit={handleSubmit} className="space-y-4">
                            <div>
                                <label className="block text-sm font-medium text-[#8b949e] mb-1">Domain</label>
                                <select name="domain" value={formData.domain} onChange={handleChange}
                                    className="w-full bg-[#0d1117] border border-[#30363d] rounded-md px-3 py-2 text-white focus:outline-none focus:border-[#58a6ff]">
                                    <option value="collegedunia.com">collegedunia.com</option>
                                    <option value="shiksha.com">shiksha.com</option>
                                    <option value="careers360.com">careers360.com</option>
                                    <option value="testbook.com">testbook.com</option>
                                </select>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-[#8b949e] mb-1">Page Type</label>
                                <select name="page_type" value={formData.page_type} onChange={handleChange}
                                    className="w-full bg-[#0d1117] border border-[#30363d] rounded-md px-3 py-2 text-white focus:outline-none focus:border-[#58a6ff]">
                                    <option value="result_page">result_page</option>
                                    <option value="exam_date_page">exam_date_page</option>
                                    <option value="syllabus_page">syllabus_page</option>
                                    <option value="admit_card_page">admit_card_page</option>
                                    <option value="counselling_page">counselling_page</option>
                                </select>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-[#8b949e] mb-1">Keyword</label>
                                <input type="text" name="keyword" value={formData.keyword} onChange={handleChange}
                                    required placeholder="e.g. ts eamcet result"
                                    className="w-full bg-[#0d1117] border border-[#30363d] rounded-md px-3 py-2 text-white focus:outline-none focus:border-[#58a6ff]" />
                            </div>
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm font-medium text-[#8b949e] mb-1">Trend Score</label>
                                    <input type="number" name="trend_score" value={formData.trend_score}
                                        onChange={handleChange} min="0" max="1" step="0.01"
                                        className="w-full bg-[#0d1117] border border-[#30363d] rounded-md px-3 py-2 text-white focus:outline-none focus:border-[#58a6ff]" />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-[#8b949e] mb-1">Competition</label>
                                    <input type="number" name="competition" value={formData.competition}
                                        onChange={handleChange} min="0" max="1" step="0.01"
                                        className="w-full bg-[#0d1117] border border-[#30363d] rounded-md px-3 py-2 text-white focus:outline-none focus:border-[#58a6ff]" />
                                </div>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-[#8b949e] mb-1">Content Gap</label>
                                <input type="number" name="content_gap" value={formData.content_gap}
                                    onChange={handleChange} min="0" max="1" step="0.01"
                                    className="w-full bg-[#0d1117] border border-[#30363d] rounded-md px-3 py-2 text-white focus:outline-none focus:border-[#58a6ff]" />
                            </div>
                            <button type="submit" disabled={loading}
                                className="w-full flex justify-center items-center gap-2 bg-[#238636] hover:bg-[#2ea043] text-white font-medium py-2 px-4 rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed mt-2">
                                {loading ? (<><Loader2 className="w-5 h-5 animate-spin" />Running AI models...</>) : 'Generate AI Recommendation'}
                            </button>
                        </form>
                    </Card>
                </div>

                {/* Right Column: Results */}
                <div className="lg:col-span-2 flex flex-col gap-6">
                    {result === null && !loading ? (
                        <Card className="flex-1 flex flex-col items-center justify-center text-center p-12 border-dashed border-[#30363d]">
                            <Brain className="w-16 h-16 text-[#30363d] mb-4" />
                            <h3 className="text-xl font-medium text-white mb-2">No AI recommendations yet</h3>
                            <p className="text-[#8b949e]">Fill the form and generate one to see prediction insights here.</p>
                        </Card>
                    ) : result !== null ? (
                        <>
                            {/* ── Metric Cards with Explanation Panels ── */}
                            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                                <MetricCard
                                    icon={TrendingUp}
                                    iconColor="#58a6ff"
                                    label="Predicted Traffic"
                                    value={result.predicted_traffic_index != null  ? formatNumber(result.predicted_traffic_index * 1000000)  : 'N/A'}
                                    explanation={trafficExplanation}
                                />
                                <MetricCard
                                    icon={Activity}
                                    iconColor="#3fb950"
                                    label="Confidence Score"
                                    value={result.confidence_score != null ? `${result.confidence_score}%` : 'N/A'}
                                    explanation={confidenceExplanation}
                                />
                                <MetricCard
                                    icon={DollarSign}
                                    iconColor="#e3b341"
                                    label="Revenue Potential"
                                    value={result.revenue != null ? `$${formatNumber(result.revenue)}` : 'N/A'}
                                    explanation={revenueExplanation}
                                />
                                <MetricCard
                                    icon={Target}
                                    iconColor="#d2a8ff"
                                    label="Strategic Score"
                                    value={result.strategic_score != null ? result.strategic_score : 'N/A'}
                                    explanation={strategicExplanation}
                                />
                            </div>

                            {/* ── Competitor Prediction Panel ── */}
                            <Card className="border-l-4 border-l-[#d2a8ff]">
                                <h2 className="text-lg font-semibold text-white mb-4 border-b border-[#30363d] pb-2">
                                    Competitor Content Prediction
                                </h2>
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                    <div className="space-y-4">
                                        <div>
                                            <span className="block text-[10px] uppercase font-bold text-[#8b949e] tracking-wider mb-1">Competitor Domain</span>
                                            <span className="text-white font-medium px-2 py-1 bg-[#21262d] rounded inline-block">
                                                {result.competitor || formData.domain || 'N/A'}
                                            </span>
                                        </div>
                                        <div>
                                            <span className="block text-[10px] uppercase font-bold text-[#8b949e] tracking-wider mb-1">Predicted Topic</span>
                                            <span className="text-lg text-white font-semibold flex items-center gap-2">
                                                <ChevronRight className="w-5 h-5 text-[#d2a8ff]" />
                                                {result.competitor_predicted_topic?.description || 'N/A'}
                                            </span>
                                        </div>
                                        <ExplainBox color="#d2a8ff">{competitorExplanation}</ExplainBox>
                                    </div>
                                    <div className="space-y-4">
                                        <div className="bg-[#1f2428] p-3 rounded-lg border border-[#30363d]">
                                            <span className="block text-[10px] uppercase font-bold text-[#f85149] tracking-wider mb-1">Competitor Publish Date</span>
                                            <span className="text-white font-medium block">
                                                {result.competitor_next_update_date || 'N/A'}
                                            </span>
                                        </div>
                                        <div className="bg-[#1a4a2b] p-3 rounded-lg border border-[#29743c]">
                                            <span className="block text-[10px] uppercase font-bold text-[#3fb950] tracking-wider mb-1">Recommended Action</span>
                                            <span className="text-white font-bold block">
                                                {result.action_plan || 'N/A'}
                                            </span>
                                        </div>
                                        <ExplainBox color="#3fb950">{actionExplanation}</ExplainBox>
                                    </div>
                                </div>
                            </Card>

                            {/* ── AI Strategy Recommendation ── */}
                            <Card className="bg-[#21262d] border-[#58a6ff]">
                                <h3 className="text-sm font-semibold text-[#58a6ff] uppercase tracking-wider mb-2 flex items-center gap-2">
                                    <Brain className="w-4 h-4" />
                                    AI Strategy Recommendation
                                </h3>
                                <p className="text-lg text-white leading-relaxed font-medium mb-1">
                                    {recommendationText}
                                </p>
                                <ExplainBox color="#58a6ff">{strategyExplanation}</ExplainBox>
                            </Card>
                        </>
                    ) : (
                        <Card className="flex-1 flex flex-col items-center justify-center p-12">
                            <Loader2 className="w-10 h-10 text-[#58a6ff] animate-spin mb-4" />
                            <p className="text-[#8b949e] animate-pulse">Running AI models and generating predictions...</p>
                        </Card>
                    )}
                </div>
            </div>

            {/* History Table */}
            <div>
                <h2 className="text-xl font-semibold text-white mb-4 pb-2 border-b border-[#30363d]">Previous AI Predictions</h2>
                <Card className="p-0 overflow-hidden">
                    <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="bg-[#21262d] text-[#8b949e] text-xs uppercase tracking-wider">
                                    <th className="p-4 font-medium">Date</th>
                                    <th className="p-4 font-medium">Page</th>
                                    <th className="p-4 font-medium text-right">Predicted Traffic</th>
                                    <th className="p-4 font-medium">Competitor</th>
                                    <th className="p-4 font-medium">Recommended Publish Date</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-[#30363d]">
                                {history && history.length > 0 ? (
                                    history.map((item, idx) => (
                                        <tr key={idx} className="hover:bg-[#21262d] transition-colors text-sm">
                                            <td className="p-4 text-[#c9d1d9] whitespace-nowrap">{item.date || item.created_at || 'Recently'}</td>
                                            <td className="p-4 text-white font-medium">{item.page || item.keyword || 'Unknown'}</td>
                                            <td className="p-4 text-right whitespace-nowrap text-[#58a6ff] font-medium">
                                                {item.predicted_traffic_index != null ? formatNumber(item.predicted_traffic_index) : (item.predicted_traffic != null ? formatNumber(item.predicted_traffic) : 'N/A')}
                                            </td>
                                            <td className="p-4 text-[#8b949e]">
                                                {item.competitor || (item.competitor_prediction && item.competitor_prediction.competitor) || 'N/A'}
                                            </td>
                                            <td className="p-4 whitespace-nowrap">
                                                <span className="px-2 py-1 bg-[#1a4a2b] text-[#3fb950] border border-[#29743c] rounded text-xs font-bold">
                                                    {item.competitor_next_update_date || item.action_plan || 'N/A'}
                                                </span>
                                            </td>
                                        </tr>
                                    ))
                                ) : (
                                    <tr>
                                        <td colSpan={5} className="p-8 text-center text-[#8b949e]">No prediction history found.</td>
                                    </tr>
                                )}
                            </tbody>
                        </table>
                    </div>
                </Card>
            </div>
        </div>
    );
};

export default AiRecommendations;