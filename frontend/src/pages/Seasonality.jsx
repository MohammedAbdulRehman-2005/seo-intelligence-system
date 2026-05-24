import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { fetchSeasonality } from '../services/api';
import {
    ComposedChart,
    Area,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer
} from 'recharts';
import clsx from 'clsx';
import { Target, AlertCircle, Calendar } from 'lucide-react';

const Card = ({ children, className }) => (
    <div className={clsx("bg-[#161b22] border border-[#30363d] rounded-lg shadow-sm p-4", className)}>
        {children}
    </div>
);

const Skeleton = ({ className }) => (
    <div className={clsx("animate-pulse bg-[#21262d] rounded", className)}></div>
);

const Seasonality = () => {
    const { data: seasonality, isLoading } = useQuery({
        queryKey: ['seasonality'],
        queryFn: fetchSeasonality,
    });

    return (
        <div className="min-h-screen bg-[#0d1117] text-[#c9d1d9] font-sans p-6">

            {/* Header Bar */}
            <div className="mb-6 border-b border-[#30363d] pb-4">
                <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                    <Calendar className="text-[#3fb950] w-7 h-7" />
                    Seasonality & Gap Exploitation
                </h1>
                <p className="text-sm text-[#8b949e] mt-1">12-Month Traffic Curve & Competitor Activity Volumes</p>
            </div>

            {/* 1. Heatmap-style Chart */}
            <div className="mb-8">
                <Card className="h-[400px] flex flex-col pt-2">
                    <h2 className="text-lg font-semibold text-white mb-4 pl-2">Market Volume vs Competitor Activity</h2>
                    {isLoading ? (
                        <div className="w-full h-full flex items-center justify-center"><Skeleton className="w-[95%] h-[90%]" /></div>
                    ) : (
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart data={seasonality} margin={{ top: 20, right: 20, bottom: 20, left: 0 }}>
                                <CartesianGrid stroke="#30363d" strokeDasharray="3 3" />
                                <XAxis dataKey="month_name" stroke="#8b949e" />
                                <YAxis stroke="#8b949e" />
                                <Tooltip
                                    contentStyle={{ backgroundColor: '#161b22', borderColor: '#30363d', color: '#c9d1d9' }}
                                    itemStyle={{ color: '#c9d1d9' }}
                                />
                                <Legend />
                                <Area type="monotone" dataKey="combined_avg" name="Combined Search Trend" fill="#1f6feb" stroke="#58a6ff" fillOpacity={0.3} />
                                <Line type="monotone" dataKey="c360_activity_index" name="Careers360 Activity" stroke="#f85149" strokeWidth={3} dot={{ r: 4 }} />
                                <Line type="monotone" dataKey="shiksha_activity_index" name="Shiksha Activity" stroke="#d2a8ff" strokeWidth={3} dot={{ r: 4 }} />
                                <Line type="step" dataKey="opportunity_index" name="Our Opportunity Index" stroke="#e3b341" strokeDasharray="5 5" strokeWidth={3} dot={{ r: 4 }} />
                            </ComposedChart>
                        </ResponsiveContainer>
                    )}
                </Card>
            </div>

            {/* 2. Monthly Table */}
            <div className="mb-8">
                <h2 className="text-xl font-semibold text-white mb-4 pb-2 border-b border-[#30363d]">Month-by-Month Gap Analysis</h2>
                <Card className="p-0 overflow-hidden">
                    <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="bg-[#21262d] text-[#8b949e] text-xs uppercase tracking-wider">
                                    <th className="p-4 font-medium">Month</th>
                                    <th className="p-4 font-medium text-right">Combined Trend</th>
                                    <th className="p-4 font-medium text-right">C360 Activity</th>
                                    <th className="p-4 font-medium text-right">Shiksha Activity</th>
                                    <th className="p-4 font-medium text-right">Gap Score (Opp)</th>
                                    <th className="p-4 font-medium text-center">Our Publish Month</th>
                                    <th className="p-4 font-medium">Phase</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-[#30363d]">
                                {isLoading ? (
                                    Array(5).fill(0).map((_, i) => (
                                        <tr key={i}><td colSpan={7} className="p-4"><Skeleton className="h-6 w-full" /></td></tr>
                                    ))
                                ) : seasonality?.map((row, i) => {
                                    const isJuly = row.month === 7;
                                    const isJune = row.month === 6;

                                    // Highlight logic
                                    let rowClass = "hover:bg-[#21262d] transition-colors";
                                    if (isJuly) rowClass = "bg-[#1a4a2b] bg-opacity-30 border-l-4 border-l-[#3fb950]";
                                    if (isJune) rowClass = "bg-[#4a3a16] bg-opacity-30 border-l-4 border-l-[#e3b341]";

                                    return (
                                        <tr key={i} className={rowClass}>
                                            <td className="p-4 text-white font-bold">{row.month_name}</td>
                                            <td className="p-4 text-right font-mono text-[#58a6ff]">{row.combined_avg.toFixed(1)}</td>
                                            <td className="p-4 text-right font-mono">
                                                <span className={clsx("px-2 py-1 rounded", isJuly && row.c360_activity_index === 0 ? "bg-[#f85149] text-white font-bold" : "text-[#c9d1d9]")}>
                                                    {row.c360_activity_index}
                                                </span>
                                            </td>
                                            <td className="p-4 text-right font-mono">
                                                <span className={clsx(isJune && row.shiksha_activity_index === 0 ? "text-[#d2a8ff] font-bold" : "text-[#c9d1d9]")}>
                                                    {row.shiksha_activity_index}
                                                </span>
                                            </td>
                                            <td className="p-4 text-right font-mono text-[#e3b341] font-bold">{row.opportunity_index}</td>
                                            <td className="p-4 text-center text-[#8b949e]">Month {row.our_publish_month}</td>
                                            <td className="p-4">
                                                <span className="bg-[#30363d] text-[#c9d1d9] text-[10px] uppercase font-bold px-2 py-1 rounded">
                                                    {row.phase.replace(/_/g, ' ')}
                                                </span>
                                            </td>
                                        </tr>
                                    )
                                })}
                            </tbody>
                        </table>
                    </div>
                </Card>
            </div>

            {/* 3. Gap Exploitation Calendar */}
            <div>
                <h2 className="text-xl font-semibold text-white mb-4 pb-2 border-b border-[#30363d]">Gap Exploitation Windows</h2>
                <div className="space-y-4">

                    <Card className="flex items-center gap-4 border-l-4 border-l-[#e3b341]">
                        <div className="bg-[#4a3a16] p-3 rounded-full text-[#e3b341]">
                            <Target className="w-6 h-6" />
                        </div>
                        <div className="flex-grow">
                            <h3 className="text-lg font-bold text-white tracking-tight">JUNE WINDOW — Shiksha Silent, C360 = 1 Snap</h3>
                            <p className="text-sm text-[#8b949e] mt-1">Deploy high-value target assets between June 1 - 30 while competitor cadence is heavily depressed.</p>
                        </div>
                        <div className="text-right">
                            <span className="text-2xl font-black text-[#e3b341]">30 Days</span>
                        </div>
                    </Card>

                    <Card className="flex items-center gap-4 border-l-4 border-l-[#3fb950]">
                        <div className="bg-[#1a4a2b] p-3 rounded-full text-[#3fb950]">
                            <AlertCircle className="w-6 h-6" />
                        </div>
                        <div className="flex-grow">
                            <h3 className="text-lg font-bold text-white tracking-tight">JULY WINDOW — C360 Absent, TG = 100</h3>
                            <p className="text-sm text-[#8b949e] mt-1">Absolute maximum opportunity index (95). Exploit counselling phase entirely uncontested by C360.</p>
                        </div>
                        <div className="text-right">
                            <span className="text-2xl font-black text-[#3fb950]">31 Days</span>
                        </div>
                    </Card>

                    <Card className="flex items-center gap-4 border-l-4 border-l-[#58a6ff]">
                        <div className="bg-[#1f6feb] bg-opacity-20 p-3 rounded-full text-[#58a6ff]">
                            <Target className="w-6 h-6" />
                        </div>
                        <div className="flex-grow">
                            <h3 className="text-lg font-bold text-white tracking-tight">APRIL WINDOW — Shiksha Silent</h3>
                            <p className="text-sm text-[#8b949e] mt-1">Pre-exam ramp up. Attack structural content gaps before May peaking occurs.</p>
                        </div>
                        <div className="text-right">
                            <span className="text-2xl font-black text-[#58a6ff]">30 Days</span>
                        </div>
                    </Card>

                </div>
            </div>

        </div>
    );
};

export default Seasonality;
