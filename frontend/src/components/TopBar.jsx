import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { format } from 'date-fns';
import { fetchCurrentTrend } from '../services/api';
import clsx from 'clsx';
import { Zap, TrendingUp, AlertCircle } from 'lucide-react';

const TopBar = () => {
    const { data: trend } = useQuery({
        queryKey: ['currentTrend'],
        queryFn: fetchCurrentTrend,
        refetchInterval: 60000,
    });

    const today = new Date();
    const currentMonth = today.getMonth() + 1;

    const getPhase = () => {
        if (currentMonth === 5) return "EXAM PEAK";
        if (currentMonth === 7) return "COUNSELLING PEAK";
        if ([3, 4].includes(currentMonth)) return "PRE EXAM RISING";
        return "OFF SEASON MAINT";
    };

    const tsScore = trend?.ts_score || 0;
    const combinedScore = trend ? (trend.ts_score + trend.tg_score).toFixed(1) : "0.0";
    const isHighTrend = Number(combinedScore) > 50;
    const isMarchTriggerActive = tsScore >= 18 && currentMonth === 3;

    return (
        <div className="h-16 bg-[#161b22] border-b border-[#30363d] flex items-center justify-between px-6 sticky top-0 z-10 w-full">

            {/* Left side: Date & Phase */}
            <div className="flex items-center gap-4">
                <span className="text-[#8b949e] font-medium text-sm">
                    {format(today, 'EEEE, MMMM d, yyyy')}
                </span>
                <div className="h-4 w-px bg-[#30363d]"></div>
                <span className="text-xs font-bold text-[#c9d1d9] tracking-widest uppercase flex items-center gap-1.5 opacity-80">
                    <Zap className="w-3.5 h-3.5 text-[#e3b341]" />
                    PHASE: {getPhase()}
                </span>
            </div>

            {/* Right side: Active Alerts & Trend Ticket */}
            <div className="flex items-center gap-4">

                {isMarchTriggerActive && (
                    <div className="flex items-center gap-2 bg-[#4a1c1d] border border-[#f85149] text-[#ff7b72] px-3 py-1.5 rounded animate-pulse">
                        <AlertCircle className="w-4 h-4" />
                        <span className="text-xs font-black uppercase tracking-wide">
                            ⚡ March Trigger Active — Publish NOW
                        </span>
                    </div>
                )}

                <div className="h-6 w-px bg-[#30363d] mx-2"></div>

                {/* Global Trend Status */}
                <div className="flex items-center gap-3 bg-[#0d1117] border border-[#30363d] rounded-full px-4 py-1.5 shadow-sm">
                    <TrendingUp className={clsx("w-4 h-4", isHighTrend ? "text-[#f85149]" : "text-[#58a6ff]")} />
                    <div className="flex flex-col">
                        <span className="text-[9px] uppercase font-bold text-[#8b949e] leading-none mb-0.5 tracking-wider">
                            Live Trend Volume
                        </span>
                        <span className={clsx("text-sm font-bold font-mono leading-none", isHighTrend ? "text-[#f85149]" : "text-[#c9d1d9]")}>
                            {combinedScore} <span className="text-[#8b949e] font-normal text-xs ml-1">IDX</span>
                        </span>
                    </div>
                </div>

            </div>

        </div>
    );
};

export default TopBar;
