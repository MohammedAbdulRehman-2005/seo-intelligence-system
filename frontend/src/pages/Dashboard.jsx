import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { format, differenceInDays } from 'date-fns';
import {
    fetchDashboard,
    fetchCalendarGantt,
    fetchCurrentTrend,
    fetchSeasonality,
    fetchCompetitorPredictions
} from '../services/api';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import clsx from 'clsx';
import { Target, Users, Key, AlertTriangle, TrendingUp, HelpCircle } from 'lucide-react';

const Card = ({ children, className }) => (
    <div className={clsx("bg-[#161b22] border border-[#30363d] rounded-lg shadow-sm p-4", className)}>
        {children}
    </div>
);

const Skeleton = ({ className }) => (
    <div className={clsx("animate-pulse bg-[#21262d] rounded", className)}></div>
);

const Dashboard = () => {
    const today = new Date();
    const currentMonth = today.getMonth() + 1; // 1-indexed (Jan = 1)

    // Fetch API Queries
    const { data: dashboard, isLoading: isLoadingDash } = useQuery({
        queryKey: ['dashboard'],
        queryFn: fetchDashboard,
    });

    const { data: trend, isLoading: isLoadingTrend } = useQuery({
        queryKey: ['currentTrend'],
        queryFn: fetchCurrentTrend,
    });

    const { data: calendar, isLoading: isLoadingCal } = useQuery({
        queryKey: ['calendarGantt'],
        queryFn: fetchCalendarGantt,
    });

    const { data: seasonality, isLoading: isLoadingSeas } = useQuery({
        queryKey: ['seasonality'],
        queryFn: fetchSeasonality,
    });

    const { data: c360Pred, isLoading: isLoadingC360 } = useQuery({
        queryKey: ['competitor', 'careers360.com'],
        queryFn: () => fetchCompetitorPredictions('careers360.com'),
    });

    const { data: shikhaPred, isLoading: isLoadingShiksha } = useQuery({
        queryKey: ['competitor', 'shiksha.com'],
        queryFn: () => fetchCompetitorPredictions('shiksha.com'),
    });

    // Calculate generic states
    const combinedTrend = trend ? (trend.ts_score + trend.tg_score).toFixed(1) : 0;
    const isHighTrend = Number(combinedTrend) > 50;

    // Header Phase Badge Logic
    const renderPhaseBadge = () => {
        if (currentMonth === 5) return <span className="bg-red-900 text-red-100 text-sm px-3 py-1 rounded-full font-bold">🔥 EXAM PEAK</span>;
        if (currentMonth === 7) return <span className="bg-red-900 text-red-100 text-sm px-3 py-1 rounded-full font-bold">🔥 COUNSELLING PEAK</span>;
        if ([3, 4].includes(currentMonth)) return <span className="bg-orange-900 text-orange-100 text-sm px-3 py-1 rounded-full font-bold">⚡ RISING SEASON</span>;
        return <span className="bg-gray-700 text-gray-300 text-sm px-3 py-1 rounded-full font-bold">💤 Off Season</span>;
    };

    const blindSpots = [
        ...(c360Pred?.blind_spots?.map(bs => ({ ...bs, competitor: 'Careers360' })) || []),
        ...(shikhaPred?.blind_spots?.map(bs => ({ ...bs, competitor: 'Shiksha' })) || [])
    ];

    const isLoadingBlindSpots = isLoadingC360 || isLoadingShiksha;

    return (
        <div className="min-h-screen bg-[#0d1117] text-[#c9d1d9] font-sans p-6">

            {/* 1. Header Bar */}
            <div className="flex justify-between items-center mb-6 border-b border-[#30363d] pb-4">
                <div>
                    <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                        SEO Intelligence System <span className="text-[#d2a8ff]">— TG EAPCET</span>
                    </h1>
                    <p className="text-sm text-[#8b949e] mt-1">{format(today, 'PPPP')}</p>
                </div>
                <div>
                    {renderPhaseBadge()}
                </div>
            </div>

            {/* 2. KPI Row */}
            <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-6">
                <Card className="flex flex-col items-center justify-center text-center">
                    <Users className="w-6 h-6 text-[#58a6ff] mb-2" />
                    <h3 className="text-xs font-semibold text-[#8b949e] uppercase tracking-wider mb-1">Competitors Tracked</h3>
                    {isLoadingDash ? <Skeleton className="h-9 w-16" /> : (
                        <p className="text-3xl font-bold text-white">{dashboard?.competitors_tracked ?? 0}</p>
                    )}
                </Card>

                <Card className="flex flex-col items-center justify-center text-center">
                    <Key className="w-6 h-6 text-[#3fb950] mb-2" />
                    <h3 className="text-xs font-semibold text-[#8b949e] uppercase tracking-wider mb-1">Uncontested Keywords</h3>
                    {isLoadingDash ? <Skeleton className="h-9 w-16" /> : (
                        <p className="text-3xl font-bold text-[#3fb950]">{dashboard?.uncontested_keywords || 0}</p>
                    )}
                </Card>

                <Card className="flex flex-col items-center justify-center text-center">
                    <AlertTriangle className="w-6 h-6 text-[#f85149] mb-2" />
                    <h3 className="text-xs font-semibold text-[#8b949e] uppercase tracking-wider mb-1">CRITICAL Actions</h3>
                    {isLoadingDash ? <Skeleton className="h-9 w-16" /> : (
                        <p className="text-3xl font-bold text-white">{dashboard?.critical_actions || 0}</p>
                    )}
                </Card>

                <Card className="flex flex-col items-center justify-center text-center">
                    <Target className="w-6 h-6 text-[#d2a8ff] mb-2" />
                    <h3 className="text-xs font-semibold text-[#8b949e] uppercase tracking-wider mb-1">Next Comp. Update</h3>
                    {isLoadingDash ? <Skeleton className="h-9 w-32" /> : (() => {
                        const nextUpdate = dashboard?.next_competitor_update;
                        const label = nextUpdate?.competitor ?? nextUpdate?.competitor_name ?? 'N/A';
                        const dateDisplay = nextUpdate
                            ? nextUpdate.predicted_date
                            ?? `${nextUpdate.predicted_month}/${nextUpdate.predicted_year}`
                            : '--';
                        return (
                            <div className="flex flex-col">
                                <span className="text-lg font-bold text-white">{label}</span>
                                <span className="text-sm text-[#8b949e]">{dateDisplay}</span>
                                {nextUpdate?.probability != null && (
                                    <span className="text-xs text-[#d2a8ff] mt-1">
                                        P={Math.round(nextUpdate.probability * 100)}%
                                    </span>
                                )}
                            </div>
                        );
                    })()}
                </Card>

                <Card className="flex flex-col items-center justify-center text-center">
                    <TrendingUp className={clsx("w-6 h-6 mb-2", isHighTrend ? "text-[#f85149]" : "text-[#58a6ff]")} />
                    <h3 className="text-xs font-semibold text-[#8b949e] uppercase tracking-wider mb-1">Current Trend Score</h3>
                    {isLoadingTrend ? <Skeleton className="h-9 w-16" /> : (
                        <p className={clsx("text-3xl font-bold", isHighTrend ? "text-[#f85149]" : "text-[#58a6ff]")}>
                            {combinedTrend}
                        </p>
                    )}
                </Card>
            </div>

            {/* 3. Two-Column Section */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                {/* LEFT: Blind Spots */}
                <div className="lg:col-span-1 space-y-4">
                    <h2 className="text-xl font-semibold text-white mb-2 pb-2 border-b border-[#30363d]">Competitor Blind Spots</h2>

                    {isLoadingBlindSpots ? (
                        Array(3).fill(0).map((_, i) => <Skeleton key={i} className="h-24 w-full" />)
                    ) : blindSpots.length === 0 ? (
                        <div className="text-[#8b949e] italic p-4 text-center">No active tactical blind spots found.</div>
                    ) : (
                        blindSpots.map((spot, idx) => {
                            // Create dynamic visual elements extrapolating standard API outputs.
                            const isConfirmed = spot.years_confirmed >= 3;
                            const title = `🎯 ${spot.competitor} ${spot.type}`;
                            const daysWindow = spot.month === 7 ? '31-day window' : spot.month === 6 ? '30-day window' : '46-day window';
                            const confPercent = Math.round(spot.confidence * 100);

                            return (
                                <Card key={idx} className="relative overflow-hidden border-l-4 border-l-[#d2a8ff]">
                                    <div className="flex justify-between items-start mb-2">
                                        <h3 className="text-white font-semibold pr-4">{title}</h3>
                                        <span className="bg-[#1f6feb] text-white text-[10px] uppercase px-2 py-1 rounded font-bold whitespace-nowrap">
                                            {isConfirmed ? '3 Years Confirmed' : 'Verified Window'}
                                        </span>
                                    </div>
                                    <div className="flex gap-4 text-sm mt-3 border-t border-[#30363d] pt-2">
                                        <div className="flex items-center gap-1 text-[#8b949e]">
                                            <span className="text-yellow-500">⏳</span> {daysWindow}
                                        </div>
                                        <div className="flex items-center gap-1 text-[#8b949e]">
                                            <span className="text-[#3fb950]">🎯</span> {confPercent}% Conf.
                                        </div>
                                    </div>
                                </Card>
                            );
                        })
                    )}
                </div>

                {/* RIGHT: Trend Chart */}
                <div className="lg:col-span-2 flex flex-col">
                    <h2 className="text-xl font-semibold text-white mb-2 pb-2 border-b border-[#30363d]">Seasonality Trend Curves</h2>
                    <Card className="flex-grow h-full min-h-[300px] p-2">
                        {isLoadingSeas ? (
                            <div className="w-full h-full flex items-center justify-center"><Skeleton className="w-[90%] h-[90%]" /></div>
                        ) : seasonality && seasonality.length > 0 ? (
                            <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={seasonality} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
                                    <XAxis dataKey="month_name" stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                    <YAxis stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                    <Tooltip
                                        contentStyle={{ backgroundColor: '#161b22', borderColor: '#30363d', color: '#c9d1d9' }}
                                        itemStyle={{ color: '#c9d1d9' }}
                                    />
                                    <Legend />
                                    <Line type="monotone" dataKey="ts_avg" name="TS EAMCET Index" stroke="#58a6ff" strokeWidth={3} dot={{ r: 4, fill: "#58a6ff" }} activeDot={{ r: 6 }} />
                                    <Line type="monotone" dataKey="tg_avg" name="TG EAPCET Index" stroke="#e3b341" strokeWidth={3} dot={{ r: 4, fill: "#e3b341" }} />
                                </LineChart>
                            </ResponsiveContainer>
                        ) : (
                            <div className="text-[#8b949e] flex items-center justify-center h-full">No seasonality data available</div>
                        )}
                    </Card>
                </div>
            </div>

            {/* 4. CRITICAL Actions Table */}
            <div className="mb-6">
                <h2 className="text-xl font-semibold text-white mb-4 pb-2 border-b border-[#30363d]">Execution Calendar (CRITICAL Actions)</h2>
                <Card className="p-0 overflow-hidden">
                    <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="bg-[#21262d] text-[#8b949e] text-xs uppercase tracking-wider">
                                    <th className="p-4 font-medium">Page Slug</th>
                                    <th className="p-4 font-medium">Deadline</th>
                                    <th className="p-4 font-medium" colSpan={2}>Countdown / Advantage</th>
                                    <th className="p-4 font-medium">Priority</th>
                                    <th className="p-4 font-medium">Status</th>
                                    <th className="p-4 font-medium text-right">Revenue Idx</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-[#30363d]">
                                {isLoadingCal ? (
                                    Array(5).fill(0).map((_, i) => (
                                        <tr key={i}>
                                            <td colSpan={7} className="p-4"><Skeleton className="h-6 w-full" /></td>
                                        </tr>
                                    ))
                                ) : calendar?.pages && calendar.pages.length > 0 ? (
                                    calendar.pages.map((page, i) => {
                                        const daysRemaining = differenceInDays(new Date(page.deadline), today);

                                        let colorClass = "text-[#3fb950] bg-[#1a4a2b] border-[#29743c]"; // >30 Green
                                        if (daysRemaining < 0) {
                                            colorClass = "text-[#8b949e] bg-[#21262d] border-[#30363d]"; // Overdue/Past
                                        } else if (daysRemaining < 7) {
                                            colorClass = "text-[#f85149] bg-[#4a1c1d] border-[#742b2d]"; // Red < 7
                                        } else if (daysRemaining <= 30) {
                                            colorClass = "text-[#e3b341] bg-[#4a3a16] border-[#7a5c20]"; // Orange 7-30
                                        }

                                        return (
                                            <tr key={i} className="hover:bg-[#21262d] transition-colors">
                                                <td className="p-4 text-white font-medium break-words leading-tight">
                                                    {page.slug}
                                                </td>
                                                <td className="p-4 text-[#c9d1d9] whitespace-nowrap">
                                                    {format(new Date(page.deadline), 'MMM d, yyyy')}
                                                </td>
                                                <td className="p-4 w-1 flex items-center pr-2">
                                                    <div className={clsx("px-2 py-1 text-xs font-bold rounded border whitespace-nowrap", colorClass)}>
                                                        {daysRemaining >= 0 ? `${daysRemaining} days left` : 'Passed'}
                                                    </div>
                                                </td>
                                                <td className="p-4 text-[#8b949e] whitespace-nowrap">
                                                    +{page.days_advantage} days adv.
                                                </td>
                                                <td className="p-4">
                                                    <span className={clsx(
                                                        "px-2 py-1 text-[10px] font-bold uppercase rounded",
                                                        page.priority === 'CRITICAL' ? 'bg-[#f85149] text-white' :
                                                            page.priority === 'HIGH' ? 'bg-[#e3b341] text-black' :
                                                                'bg-[#30363d] text-white'
                                                    )}>
                                                        {page.priority}
                                                    </span>
                                                </td>
                                                <td className="p-4">
                                                    <span className={clsx(
                                                        "px-2 py-1 text-[10px] rounded uppercase font-bold",
                                                        page.status === 'published' ? 'text-[#3fb950]' :
                                                            page.status === 'pending' ? 'text-[#58a6ff]' : 'text-[#8b949e]'
                                                    )}>
                                                        {page.status}
                                                    </span>
                                                </td>
                                                <td className="p-4 text-right">
                                                    <span className="font-mono text-[#d2a8ff] bg-[#31204a] px-2 py-1 rounded">
                                                        {page.revenue_index}
                                                    </span>
                                                </td>
                                            </tr>
                                        );
                                    })
                                ) : (
                                    <tr>
                                        <td colSpan={7} className="p-4 text-center text-[#8b949e]">No calendar items tracked.</td>
                                    </tr>
                                )}
                            </tbody>
                        </table>
                    </div>
                </Card>
            </div>

            {/* 5. Quick Stats Row */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Card className="flex items-center gap-4">
                    <div className="bg-[#21262d] p-3 rounded-full">
                        <HelpCircle className="w-5 h-5 text-[#8b949e]" />
                    </div>
                    <div>
                        <h4 className="text-sm font-semibold text-[#8b949e]">URL Mismatch Advantage</h4>
                        <p className="text-xl font-bold text-white mt-1">100% Tracking</p>
                    </div>
                </Card>

                <Card className="flex items-center gap-4">
                    <div className="bg-[#21262d] p-3 rounded-full">
                        <Target className="w-5 h-5 text-[#3fb950]" />
                    </div>
                    <div>
                        <h4 className="text-sm font-semibold text-[#8b949e]">Models Loaded</h4>
                        {isLoadingDash ? <Skeleton className="h-7 w-24 mt-1" /> : (
                            <p className="text-xl font-bold text-white mt-1">
                                {dashboard?.models_loaded ?? 0} / {dashboard?.models_total ?? 0}
                            </p>
                        )}
                    </div>
                </Card>

                <Card className="flex items-center gap-4">
                    <div className="bg-[#21262d] p-3 rounded-full">
                        <Users className="w-5 h-5 text-[#58a6ff]" />
                    </div>
                    <div>
                        <h4 className="text-sm font-semibold text-[#8b949e]">Model Engine</h4>
                        {isLoadingDash ? <Skeleton className="h-7 w-24 mt-1" /> : (() => {
                            const modelOnline = dashboard?.model_engine_online === true;
                            return (
                                <div style={{
                                    display: 'flex', alignItems: 'center', gap: 8,
                                    color: modelOnline ? '#3fb950' : '#ff7b72',
                                    marginTop: 4,
                                }}>
                                    <span style={{
                                        width: 10, height: 10, borderRadius: '50%',
                                        background: modelOnline ? '#3fb950' : '#ff7b72',
                                        display: 'inline-block', flexShrink: 0,
                                    }} />
                                    <span className="font-bold text-sm">
                                        {modelOnline ? 'ONLINE' : 'OFFLINE'}
                                    </span>
                                </div>
                            );
                        })()}
                    </div>
                </Card>
            </div>

        </div>
    );
};

export default Dashboard;
