import React, { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { format, differenceInDays, addMonths, startOfMonth, endOfMonth } from 'date-fns';
import { fetchCalendarGantt } from '../services/api';
import clsx from 'clsx';
import { Calendar as CalendarIcon, List, Clock, CheckCircle, AlertTriangle, FileText } from 'lucide-react';

const Card = ({ children, className }) => (
    <div className={clsx("bg-[#161b22] border border-[#30363d] rounded-lg shadow-sm p-4", className)}>
        {children}
    </div>
);

const Skeleton = ({ className }) => (
    <div className={clsx("animate-pulse bg-[#21262d] rounded", className)}></div>
);

const Calendar = () => {
    const [view, setView] = useState('gantt'); // 'gantt' or 'list'
    const [sortConfig, setSortConfig] = useState({ key: 'deadline', direction: 'asc' });
    const [localStatuses, setLocalStatuses] = useState({});

    const { data, isLoading } = useQuery({
        queryKey: ['calendarGantt'],
        queryFn: fetchCalendarGantt,
    });

    const pages = data?.pages || [];

    // Combine server data with locally modified statuses
    const displayPages = pages.map((p, idx) => ({
        ...p,
        id: idx, // Use index as ID since API didn't provide one
        currentStatus: localStatuses[idx] || p.status
    }));

    const today = new Date();

    // Summary Stats
    const totalPages = displayPages.length;
    const publishedCount = displayPages.filter(p => p.currentStatus === 'published').length;
    const pendingCritical = displayPages.filter(p => p.currentStatus === 'pending' && p.priority === 'CRITICAL').length;

    const nextDeadlinePage = displayPages
        .filter(p => p.currentStatus === 'pending')
        .sort((a, b) => new Date(a.deadline) - new Date(b.deadline))[0];

    // Sorting for List View
    const sortedPages = [...displayPages].sort((a, b) => {
        let aValue = a[sortConfig.key];
        let bValue = b[sortConfig.key];

        if (sortConfig.key === 'deadline') {
            aValue = new Date(aValue).getTime();
            bValue = new Date(bValue).getTime();
        }

        // Priority sorting mapping
        if (sortConfig.key === 'priority') {
            const pMap = { CRITICAL: 3, HIGH: 2, MEDIUM: 1, LOW: 0 };
            aValue = pMap[aValue] || 0;
            bValue = pMap[bValue] || 0;
        }

        if (aValue < bValue) return sortConfig.direction === 'asc' ? -1 : 1;
        if (aValue > bValue) return sortConfig.direction === 'asc' ? 1 : -1;
        return 0;
    });

    const handleSort = (key) => {
        let direction = 'asc';
        if (sortConfig.key === key && sortConfig.direction === 'asc') {
            direction = 'desc';
        }
        setSortConfig({ key, direction });
    };

    const handleStatusChange = (id, newStatus) => {
        setLocalStatuses(prev => ({ ...prev, [id]: newStatus }));
        // In a real app, you would make an API call here:
        // api.put(`/calendar/${id}/status`, { status: newStatus });
    };

    // Gantt Timeline Calcs
    const timelineStart = startOfMonth(today);
    const timelineEnd = new Date(2026, 11, 31); // Dec 2026
    const totalTimelineDays = differenceInDays(timelineEnd, timelineStart);

    const months = [];
    let curr = new Date(timelineStart);
    while (curr <= timelineEnd) {
        months.push(new Date(curr));
        curr = addMonths(curr, 1);
    }

    const getPriorityColor = (priority) => {
        if (priority === 'CRITICAL') return '#f85149';
        if (priority === 'HIGH') return '#e3b341';
        return '#58a6ff';
    };

    const getStatusColor = (status) => {
        if (status === 'published') return '#3fb950';
        if (status === 'missed') return '#8b949e';
        return null; // default to priority color if pending
    };

    return (
        <div className="min-h-screen bg-[#0d1117] text-[#c9d1d9] font-sans p-6">

            <div className="flex justify-between items-center mb-6 border-b border-[#30363d] pb-4">
                <div>
                    <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                        <CalendarIcon className="text-[#d2a8ff] w-7 h-7" />
                        Content Execution Calendar
                    </h1>
                    <p className="text-sm text-[#8b949e] mt-1">Strategic publishing timeline & deadline tracking</p>
                </div>
                <div className="flex bg-[#21262d] rounded-lg p-1 border border-[#30363d]">
                    <button
                        onClick={() => setView('gantt')}
                        className={clsx("flex items-center gap-2 px-4 py-2 rounded text-sm font-semibold transition-colors", view === 'gantt' ? "bg-[#1f6feb] text-white" : "text-[#8b949e] hover:text-white")}
                    >
                        <CalendarIcon className="w-4 h-4" /> Gantt View
                    </button>
                    <button
                        onClick={() => setView('list')}
                        className={clsx("flex items-center gap-2 px-4 py-2 rounded text-sm font-semibold transition-colors", view === 'list' ? "bg-[#1f6feb] text-white" : "text-[#8b949e] hover:text-white")}
                    >
                        <List className="w-4 h-4" /> List View
                    </button>
                </div>
            </div>

            {/* Summary Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                <Card className="flex items-center gap-4">
                    <div className="bg-[#21262d] p-3 rounded-full"><FileText className="w-6 h-6 text-[#58a6ff]" /></div>
                    <div><p className="text-sm text-[#8b949e] font-semibold">Total Pages</p><p className="text-2xl font-bold text-white">{isLoading ? '-' : totalPages}</p></div>
                </Card>
                <Card className="flex items-center gap-4">
                    <div className="bg-[#1a4a2b] bg-opacity-30 border border-[#29743c] p-3 rounded-full"><CheckCircle className="w-6 h-6 text-[#3fb950]" /></div>
                    <div><p className="text-sm text-[#8b949e] font-semibold">Published</p><p className="text-2xl font-bold text-white">{isLoading ? '-' : publishedCount}</p></div>
                </Card>
                <Card className="flex items-center gap-4 border-l-4 border-[#f85149]">
                    <div className="bg-[#4a1c1d] p-3 rounded-full"><AlertTriangle className="w-6 h-6 text-[#f85149]" /></div>
                    <div><p className="text-sm text-[#8b949e] font-semibold">Pending CRITICAL</p><p className="text-2xl font-bold text-white">{isLoading ? '-' : pendingCritical}</p></div>
                </Card>
                <Card className="flex items-center gap-4">
                    <div className="bg-[#21262d] p-3 rounded-full"><Clock className="w-6 h-6 text-[#d2a8ff]" /></div>
                    <div>
                        <p className="text-sm text-[#8b949e] font-semibold">Next Deadline</p>
                        <p className="text-lg font-bold text-white leading-tight">
                            {isLoading ? '-' : nextDeadlinePage ? format(new Date(nextDeadlinePage.deadline), 'MMM d, yyyy') : 'None'}
                        </p>
                    </div>
                </Card>
            </div>

            {isLoading ? (
                <Card className="h-96 flex items-center justify-center"><Skeleton className="w-full h-full" /></Card>
            ) : view === 'gantt' ? (
                /* Gantt View */
                <Card className="overflow-x-auto p-0">
                    <div className="min-w-[800px] p-6">
                        <div className="flex border-b border-[#30363d] pb-2 mb-4 ml-[200px] relative">
                            {months.map((m, i) => (
                                <div key={i} className="flex-1 text-xs text-[#8b949e] font-bold uppercase" style={{ minWidth: '50px' }}>
                                    {format(m, 'MMM yy')}
                                </div>
                            ))}
                        </div>

                        <div className="space-y-4">
                            {displayPages.map((page) => {
                                const deadlineDate = new Date(page.deadline);
                                const daysFromStart = differenceInDays(deadlineDate, timelineStart);
                                const pctPosition = Math.max(0, Math.min(100, (daysFromStart / totalTimelineDays) * 100));

                                // Days advantage bar extending right
                                const advPctWidth = (page.days_advantage / totalTimelineDays) * 100;

                                const markerColor = getStatusColor(page.currentStatus) || getPriorityColor(page.priority);
                                const isMissed = page.currentStatus === 'missed';

                                return (
                                    <div key={page.id} className="flex items-center group relative h-8">
                                        <div className="w-[200px] shrink-0 pr-4 text-sm font-mono truncate" title={page.slug}>
                                            <span className={clsx(page.currentStatus === 'published' ? 'text-[#3fb950] line-through opacity-70' : 'text-[#c9d1d9]')}>
                                                {page.slug}
                                            </span>
                                        </div>

                                        <div className="flex-1 relative h-full bg-[#21262d] bg-opacity-30 rounded border-y border-[#30363d]">
                                            {/* Vertical today line */}
                                            <div className="absolute top-0 bottom-0 w-px bg-[#30363d]" style={{ left: `${(differenceInDays(today, timelineStart) / totalTimelineDays) * 100}%` }}></div>

                                            {/* Deadline Marker */}
                                            <div
                                                className="absolute top-1/2 -translate-y-1/2 w-3 h-3 rounded-full cursor-pointer z-10"
                                                style={{ left: `calc(${pctPosition}% - 6px)`, backgroundColor: markerColor, opacity: isMissed ? 0.5 : 1 }}
                                            >
                                                {/* Tooltip */}
                                                <div className="hidden group-hover:block absolute bottom-full left-1/2 -translate-x-1/2 mb-2 w-max bg-[#161b22] border border-[#30363d] text-xs p-2 rounded shadow-lg z-50">
                                                    <p className="font-bold text-white mb-1">{format(deadlineDate, 'MMM d, yyyy')}</p>
                                                    <p>Status: <span className="uppercase font-bold" style={{ color: markerColor }}>{page.currentStatus}</span></p>
                                                    <p>Days left: {differenceInDays(deadlineDate, today)}</p>
                                                </div>
                                            </div>

                                            {/* Days Advantage Bar */}
                                            {page.currentStatus === 'pending' && page.days_advantage > 0 && (
                                                <div
                                                    className="absolute top-1/2 -translate-y-1/2 h-1.5 bg-[#1f6feb] bg-opacity-60 rounded-r z-0"
                                                    style={{ left: `${pctPosition}%`, width: `${advPctWidth}%` }}
                                                />
                                            )}
                                        </div>
                                    </div>
                                )
                            })}
                        </div>
                    </div>
                </Card>
            ) : (
                /* List View */
                <Card className="p-0 overflow-hidden">
                    <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="bg-[#21262d] text-[#8b949e] text-xs uppercase tracking-wider">
                                    <th className="p-4 font-medium cursor-pointer hover:text-white" onClick={() => handleSort('slug')}>Page Slug</th>
                                    <th className="p-4 font-medium cursor-pointer hover:text-white" onClick={() => handleSort('deadline')}>Deadline</th>
                                    <th className="p-4 font-medium">Days Remaining</th>
                                    <th className="p-4 font-medium cursor-pointer hover:text-white" onClick={() => handleSort('priority')}>Priority</th>
                                    <th className="p-4 font-medium">Days Adv.</th>
                                    <th className="p-4 font-medium cursor-pointer hover:text-white" onClick={() => handleSort('status')}>Status</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-[#30363d]">
                                {sortedPages.map((page) => {
                                    const daysLeft = differenceInDays(new Date(page.deadline), today);
                                    const isRed = daysLeft < 7 && daysLeft >= 0;
                                    const isOverdue = daysLeft < 0 && page.currentStatus === 'pending';

                                    return (
                                        <tr key={page.id} className="hover:bg-[#21262d] transition-colors">
                                            <td className="p-4 text-white font-mono text-sm">{page.slug}</td>
                                            <td className="p-4 text-[#c9d1d9] whitespace-nowrap">{format(new Date(page.deadline), 'MMM d, yyyy')}</td>
                                            <td className="p-4 font-bold">
                                                {page.currentStatus !== 'pending' ? (
                                                    <span className="text-[#8b949e]">—</span>
                                                ) : isOverdue ? (
                                                    <span className="text-[#f85149]">Overdue ({Math.abs(daysLeft)}d)</span>
                                                ) : (
                                                    <span className={isRed ? "text-[#f85149]" : "text-[#3fb950]"}>{daysLeft} days</span>
                                                )}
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
                                            <td className="p-4 text-[#58a6ff] font-mono text-sm">+{page.days_advantage}</td>
                                            <td className="p-4">
                                                <select
                                                    value={page.currentStatus}
                                                    onChange={(e) => handleStatusChange(page.id, e.target.value)}
                                                    className={clsx(
                                                        "bg-transparent border border-[#30363d] text-xs font-bold uppercase rounded p-1 cursor-pointer focus:outline-none focus:border-[#58a6ff]",
                                                        page.currentStatus === 'published' ? 'text-[#3fb950]' :
                                                            page.currentStatus === 'missed' ? 'text-[#8b949e]' : 'text-[#e3b341]'
                                                    )}
                                                >
                                                    <option value="pending" className="bg-[#161b22] text-[#e3b341]">Pending</option>
                                                    <option value="published" className="bg-[#161b22] text-[#3fb950]">Published</option>
                                                    <option value="missed" className="bg-[#161b22] text-[#8b949e]">Missed</option>
                                                </select>
                                            </td>
                                        </tr>
                                    )
                                })}
                            </tbody>
                        </table>
                    </div>
                </Card>
            )}

        </div>
    );
};

export default Calendar;
