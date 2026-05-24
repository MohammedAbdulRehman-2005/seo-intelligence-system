import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { fetchRevenueForecast } from '../services/api';
import clsx from 'clsx';
import {
    AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer,
    BarChart, Bar, Legend, LineChart, Line
} from 'recharts';
import { DollarSign, TrendingUp, AlertCircle, Target, ArrowUpRight } from 'lucide-react';
import PriorityBadge from '../components/PriorityBadge';

const Card = ({ children, className }) => (
    <div className={clsx("bg-[#161b22] border border-[#30363d] rounded-lg shadow-sm p-4 flex flex-col", className)}>
        {children}
    </div>
);

const Skeleton = ({ className }) => (
    <div className={clsx("animate-pulse bg-[#21262d] rounded", className)}></div>
);

const Revenue = () => {
    const { data, isLoading } = useQuery({
        queryKey: ['revenueConfig', 2026],
        queryFn: () => fetchRevenueForecast(2026),
    });

    const timelineData = data?.timeline || [];
    const breakDownData = data?.page_breakdown || [];
    const gapsData = data?.opportunity_gaps || [];

    // Stats calculations
    const totalRev = timelineData.reduce((acc, d) => acc + (d.revenue_index || 0), 0).toFixed(1);
    const totalOpp = timelineData.reduce((acc, d) => acc + (d.opportunity_revenue_index || 0), 0).toFixed(1);
    const totalLost = (totalOpp - totalRev).toFixed(1);

    return (
        <div className="min-h-screen bg-[#0d1117] text-[#c9d1d9] font-sans p-6 overflow-x-hidden">

            {/* Header Bar */}
            <div className="mb-6 border-b border-[#30363d] pb-4">
                <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                    <DollarSign className="text-[#3fb950] w-7 h-7" />
                    Monetary Forecasting & Yield Analytics
                </h1>
                <p className="text-sm text-[#8b949e] mt-1">Predictive CPM index curves modeling estimated financial return vectors vs maximum opportunity.</p>
            </div>

            {/* KPI Row */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                <Card className="flex flex-row items-center gap-4">
                    <div className="bg-[#21262d] p-3 rounded-full border border-[#30363d]"><TrendingUp className="w-6 h-6 text-[#58a6ff]" /></div>
                    <div><p className="text-sm text-[#8b949e] font-semibold uppercase">Projected Annual Index</p>
                        <p className="text-3xl font-black text-white">{isLoading ? '-' : totalRev}</p></div>
                </Card>

                <Card className="flex flex-row items-center gap-4">
                    <div className="bg-[#1a4a2b] bg-opacity-30 p-3 rounded-full border border-[#29743c]"><Target className="w-6 h-6 text-[#3fb950]" /></div>
                    <div><p className="text-sm text-[#3fb950] font-semibold uppercase">Maximum Opportunity</p>
                        <p className="text-3xl font-black text-white">{isLoading ? '-' : totalOpp}</p></div>
                </Card>

                <Card className="flex flex-row items-center gap-4 border-l-4 border-[#f85149]">
                    <div className="bg-[#4a1c1d] p-3 rounded-full border border-[#742b2d]"><AlertCircle className="w-6 h-6 text-[#f85149]" /></div>
                    <div><p className="text-sm text-[#ff7b72] font-semibold uppercase">Cumulative Revenue Loss</p>
                        <p className="text-3xl font-black text-[#f85149]">{isLoading ? '-' : totalLost}</p></div>
                </Card>
            </div>

            <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 mb-8">
                {/* 1. Monthly Revenue Curve (Area Chart) */}
                <Card className="xl:col-span-2 h-[450px]">
                    <h2 className="text-xl font-semibold text-white mb-2 pb-2 border-b border-[#30363d] flex items-center justify-between">
                        <span>Yield Progression Curve</span>
                        <span className="text-xs font-normal text-[#8b949e] bg-[#21262d] px-2 py-1 rounded">2026</span>
                    </h2>
                    {isLoading ? (
                        <div className="w-full h-full flex items-center justify-center"><Skeleton className="w-[90%] h-[90%]" /></div>
                    ) : (
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={timelineData} margin={{ top: 20, right: 30, left: 0, bottom: 0 }}>
                                <defs>
                                    <linearGradient id="colorOpp" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#f85149" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#f85149" stopOpacity={0} />
                                    </linearGradient>
                                    <linearGradient id="colorRev" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#58a6ff" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#58a6ff" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
                                <XAxis dataKey="month" stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                <YAxis stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                <RechartsTooltip
                                    contentStyle={{ backgroundColor: '#161b22', borderColor: '#30363d', color: '#c9d1d9' }}
                                    itemStyle={{ color: '#c9d1d9' }}
                                />
                                <Legend />
                                <Area type="monotone" dataKey="opportunity_revenue_index" name="Max Opportunity Gap" stroke="#f85149" strokeDasharray="5 5" fillOpacity={1} fill="url(#colorOpp)" />
                                <Area type="monotone" dataKey="revenue_index" name="Predicted Revenue Yield" stroke="#58a6ff" fillOpacity={1} fill="url(#colorRev)" />
                            </AreaChart>
                        </ResponsiveContainer>
                    )}
                </Card>

                {/* 3. Opportunity Gap Panel */}
                <Card className="xl:col-span-1 h-[450px]">
                    <h2 className="text-lg font-semibold text-white mb-4 pb-2 border-b border-[#30363d] flex items-center gap-2">
                        <ArrowUpRight className="text-[#e3b341] w-5 h-5" /> Tactical Value Add
                    </h2>
                    <div className="flex-1 overflow-y-auto space-y-3 pr-2">
                        {isLoading ? (
                            Array(4).fill(0).map((_, i) => <Skeleton key={i} className="h-20 w-full" />)
                        ) : gapsData.map((gap, i) => (
                            <div key={i} className="bg-[#21262d] p-3 rounded shadow-sm border-l-4 border-l-[#e3b341]">
                                <div className="flex justify-between items-start mb-1">
                                    <h3 className="text-white font-bold text-sm truncate max-w-[70%]" title={gap.keyword}>{gap.keyword}</h3>
                                    <span className="bg-[#4a3a16] text-[#e3b341] text-xs font-bold px-1.5 py-0.5 rounded ml-2 shrink-0">
                                        +{gap.gap_value.toFixed(1)} Yield
                                    </span>
                                </div>
                                <div className="flex justify-between items-end mt-2">
                                    <span className="text-xs text-[#8b949e] font-mono">
                                        {gap.month} — {gap.page_type}
                                    </span>
                                    <PriorityBadge tier={gap.priority_tier} />
                                </div>
                            </div>
                        ))}
                        {gapsData.length === 0 && !isLoading && (
                            <div className="text-center text-[#8b949e] italic mt-10">All opportunity gaps captured.</div>
                        )}
                    </div>
                </Card>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

                {/* 2. Page Type Revenue Breakdown (BarChart) */}
                <Card className="h-[350px]">
                    <h2 className="text-lg font-semibold text-white mb-2 pb-2 border-b border-[#30363d]">Architectural Income Distribution</h2>
                    {isLoading ? (
                        <div className="w-full h-full flex items-center justify-center"><Skeleton className="w-[90%] h-[90%]" /></div>
                    ) : (
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={breakDownData} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
                                <XAxis dataKey="page_type" stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                <YAxis stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                <RechartsTooltip
                                    cursor={{ fill: '#21262d' }}
                                    content={({ active, payload }) => {
                                        if (active && payload && payload.length) {
                                            const d = payload[0].payload;
                                            return (
                                                <div className="bg-[#161b22] border border-[#30363d] p-3 rounded text-sm text-[#c9d1d9] shadow-lg">
                                                    <p className="font-bold text-white mb-1 uppercase">{d.page_type}</p>
                                                    <p>Est. Clicks: <span className="font-mono text-[#58a6ff]">{d.estimated_clicks.toLocaleString()}</span></p>
                                                    <p>CPM Idx: <span className="font-mono text-[#3fb950]">{d.cpm_index}</span></p>
                                                    <p>Multiplier: <span className="font-mono text-[#d2a8ff]">{d.seasonal_multiplier}x</span></p>
                                                    <p className="mt-2 border-t border-[#30363d] pt-1">
                                                        Revenue Matrix: <span className="text-[#e3b341] font-bold">{d.revenue_index}</span>
                                                    </p>
                                                </div>
                                            );
                                        }
                                        return null;
                                    }}
                                />
                                <Bar dataKey="revenue_index" fill="#3fb950" radius={[4, 4, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    )}
                </Card>

                {/* 4. CPM Seasonality Line */}
                <Card className="h-[350px]">
                    <h2 className="text-lg font-semibold text-white mb-2 pb-2 border-b border-[#30363d]">CPM Multiplier Constraints</h2>
                    {isLoading ? (
                        <div className="w-full h-full flex items-center justify-center"><Skeleton className="w-[90%] h-[90%]" /></div>
                    ) : (
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={timelineData} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
                                <XAxis dataKey="month" stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                <YAxis stroke="#8b949e" tick={{ fill: '#8b949e' }} domain={[0.8, 2]} />
                                <RechartsTooltip
                                    contentStyle={{ backgroundColor: '#161b22', borderColor: '#30363d', color: '#c9d1d9' }}
                                    itemStyle={{ color: '#c9d1d9' }}
                                />
                                <Line type="step" dataKey="cpm_seasonal_index" name="CPM Seasonal Index" stroke="#d2a8ff" strokeWidth={3} dot={{ r: 4, fill: '#d2a8ff' }} />
                            </LineChart>
                        </ResponsiveContainer>
                    )}
                </Card>

            </div>

        </div>
    );
};

export default Revenue;
