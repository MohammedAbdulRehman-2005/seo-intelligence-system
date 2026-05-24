import React from 'react';
import { NavLink } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { fetchMLStatus } from '../services/api';
import clsx from 'clsx';
import { LayoutDashboard, TrendingUp, Users, Calendar as CalendarIcon, Brain, DollarSign, Bot } from 'lucide-react';

const Sidebar = () => {
    const { data: mlStatus } = useQuery({
        queryKey: ['mlStatus'],
        queryFn: fetchMLStatus,
        refetchInterval: 30000, // Poll every 30s
    });

    // Evaluate system health
    const isHealthy = mlStatus ? mlStatus.every(m => m.loaded) : false;

    const currentMonth = new Date().getMonth() + 1; // 1-12

    const getPhaseDisplay = () => {
        if (currentMonth === 5) return { bg: 'bg-[#f85149]', text: 'EXAM PEAK' };
        if (currentMonth === 7) return { bg: 'bg-[#f85149]', text: 'COUNSELLING PEAK' };
        if ([3, 4].includes(currentMonth)) return { bg: 'bg-[#e3b341]', text: 'RISING SEASON', textCol: 'text-black' };
        return { bg: 'bg-[#30363d]', text: 'OFF SEASON' };
    };
    const phase = getPhaseDisplay();

    const navItems = [
        { name: 'Dashboard', path: '/', icon: LayoutDashboard },
        { name: 'Seasonality', path: '/seasonality', icon: TrendingUp },
        { name: 'Competitors', path: '/competitors', icon: Users },
        { name: 'Calendar', path: '/calendar', icon: CalendarIcon },
        { name: 'Predictions', path: '/predictions', icon: Brain },
        { name: 'Revenue', path: '/revenue', icon: DollarSign },
        { name: 'AI Recommendations', path: '/ai-recommendations', icon: Bot },
    ];

    return (
        <aside
            className="w-64 bg-[#161b22] border-r border-[#30363d] flex flex-col shrink-0"
            style={{ minHeight: '100vh' }}
        >
            {/* Brand */}
            <div className="p-6 border-b border-[#30363d]/50">
                <h1 className="text-[#e3b341] font-black text-xl tracking-tight leading-tight">
                    SEO Intelligence <br />
                    <span className="text-white text-sm font-normal tracking-wide">SYSTEM</span>
                </h1>
            </div>

            {/* Navigation */}
            <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
                {navItems.map((item) => (
                    <NavLink
                        key={item.path}
                        to={item.path}
                        end={item.path === '/'}
                        className={({ isActive }) => clsx(
                            "flex items-center gap-3 px-4 py-3 rounded-lg font-medium transition-colors",
                            isActive
                                ? "bg-[#e3b341]/10 text-[#e3b341] border border-[#e3b341]/30"
                                : "text-[#8b949e] hover:text-[#c9d1d9] hover:bg-[#21262d]/50"
                        )}
                    >
                        {({ isActive }) => (
                            <>
                                <item.icon className={clsx("w-5 h-5", isActive ? "text-[#e3b341]" : "text-[#8b949e]")} />
                                {item.name}
                            </>
                        )}
                    </NavLink>
                ))}
            </nav>

            {/* Footer / Status */}
            <div className="p-4 border-t border-[#30363d]/50 space-y-4">

                {/* Phase Badge */}
                <div className="flex flex-col gap-1">
                    <span className="text-[10px] uppercase font-bold text-[#8b949e] tracking-wider">Current Market Phase</span>
                    <div className={clsx("px-2 py-1.5 rounded text-xs font-bold text-center", phase.bg, phase.textCol || "text-white")}>
                        {phase.text}
                    </div>
                </div>

                {/* System Health */}
                <div className="flex items-center justify-between bg-[#0d1117]/50 rounded p-2 border border-[#30363d]">
                    <span className="text-xs text-[#8b949e] flex items-center gap-2">
                        Model Engine
                    </span>
                    <div className="flex items-center gap-1.5">
                        <span className={clsx("w-2 h-2 rounded-full", isHealthy ? "bg-[#3fb950]" : "bg-[#f85149]")}></span>
                        <span className="text-[10px] font-bold uppercase" style={{ color: isHealthy ? "#3fb950" : "#f85149" }}>
                            {isHealthy ? "ONLINE" : "OFFLINE"}
                        </span>
                    </div>
                </div>

            </div>
        </aside>
    );
};

export default Sidebar;
