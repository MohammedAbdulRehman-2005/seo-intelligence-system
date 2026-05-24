import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { fetchCompetitors } from '../services/api';
import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer,
    ScatterChart,
    Scatter,
    ZAxis,
    Cell   // FIX 1: Import Cell (was missing, used as <cell> which is invalid)
} from 'recharts';
import clsx from 'clsx';
import { Activity, ShieldAlert, Link as LinkIcon, FileText, Database, ShieldOff, Calendar } from 'lucide-react';

const Card = ({ children, className }) => (
    <div className={clsx("bg-[#161b22] border border-[#30363d] rounded-lg shadow-sm p-4", className)}>
        {children}
    </div>
);

const Skeleton = ({ className }) => (
    <div className={clsx("animate-pulse bg-[#21262d] rounded", className)}></div>
);

const Competitors = () => {
    const { data: competitors, isLoading } = useQuery({
        queryKey: ['competitors'],
        queryFn: fetchCompetitors,
    });

    const chartData = competitors?.map(c => ({
        name: c.display_name || c.name,
        'Word Count': c.word_count || 0,
        'Tables': c.table_count || 0,
        'Internal Links': c.link_count || 0,
    })) || [];

    // FIX 2: Add competitors to queryKey so query re-runs when competitors loads.
    // Previously, competitors was a stale closure — the queryFn captured undefined
    // competitors at registration time and never re-fetched when data arrived.
    const { data: timelineData, isLoading: timelineLoading } = useQuery({
        queryKey: ['competitor_snapshots', competitors?.map(c => c.name)],
        queryFn: async () => {
            if (!competitors || competitors.length === 0) return [];
            const results = await Promise.all(
                competitors.map(async (c) => {
                    try {
                        const res = await fetch(`/api/v1/competitors/${c.name}/snapshots`);
                        if (!res.ok) return [];
                        const data = await res.json();
                        return data.map(d => ({
                            ...d,
                            competitor: c.display_name || c.name,
                            z: d.snapshot_count === 0 ? 100 : d.snapshot_count * 10
                        }));
                    } catch (e) {
                        return [];
                    }
                })
            );
            return results.flat();
        },
        enabled: !!competitors && competitors.length > 0
    });

    const CustomShape = (props) => {
        const { cx, cy, payload } = props;
        if (payload.snapshot_count === 0) {
            return (
                <g transform={`translate(${cx},${cy})`}>
                    <line x1="-6" y1="-6" x2="6" y2="6" stroke="#f85149" strokeWidth="3" />
                    <line x1="6" y1="-6" x2="-6" y2="6" stroke="#f85149" strokeWidth="3" />
                </g>
            );
        }
        return <circle cx={cx} cy={cy} r={Math.sqrt(payload.z) * 1.5} fill={props.fill} opacity={0.8} />;
    };

    const getEventColor = (type) => {
        if (type === 'major_update') return '#3fb950';
        if (type === 'maintenance') return '#58a6ff';
        return '#f85149';
    };

    return (
        <div className="min-h-screen bg-[#0d1117] text-[#c9d1d9] font-sans p-6">

            {/* Header Bar */}
            <div className="mb-6 border-b border-[#30363d] pb-4">
                <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                    <Activity className="text-[#f85149] w-7 h-7" />
                    Competitor Tracking & Blind Spots
                </h1>
                <p className="text-sm text-[#8b949e] mt-1">Deep architectural profiling mapping keyword execution defenses.</p>
            </div>

            {/* 1. Competitor Cards */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-8">
                {isLoading ? (
                    Array(4).fill(0).map((_, i) => <Skeleton key={i} className="h-48 w-full" />)
                ) : competitors?.map((comp) => (
                    <Card key={comp.id} className="flex flex-col">
                        <div className="flex justify-between items-start border-b border-[#30363d] pb-3 mb-3">
                            <div>
                                <h3 className="text-xl font-bold text-white">{comp.display_name}</h3>
                                <span className="text-xs text-[#8b949e] uppercase tracking-wide">{comp.strategy_type?.replace(/_/g, ' ')}</span>
                            </div>
                            <div className="text-right">
                                <span className={clsx(
                                    "px-3 py-1 rounded text-xs font-bold uppercase",
                                    comp.predictability_score > 0.8 ? "text-[#3fb950] bg-[#1a4a2b]" : "text-[#f85149] bg-[#4a1c1d]"
                                )}>
                                    {comp.predictability_score > 0.8 ? "Highly Predictable" : "Unpredictable"}
                                </span>
                                <p className="text-[10px] text-[#8b949e] mt-1">Score: {comp.predictability_score?.toFixed(2)}</p>
                            </div>
                        </div>

                        <div className="grid grid-cols-4 gap-2 mb-4">
                            <div className="text-center bg-[#21262d] rounded p-2">
                                <FileText className="w-4 h-4 mx-auto text-[#8b949e] mb-1" />
                                {/* FIX 3: Use Number() to ensure numeric rendering, not falsy 0 coercion */}
                                <span className="font-mono text-white text-sm">{Number(comp.word_count).toLocaleString()}</span>
                                <p className="text-[8px] text-[#8b949e] uppercase mt-1">Words</p>
                            </div>
                            <div className="text-center bg-[#21262d] rounded p-2">
                                <Database className="w-4 h-4 mx-auto text-[#8b949e] mb-1" />
                                <span className="font-mono text-white text-sm">{Number(comp.table_count)}</span>
                                <p className="text-[8px] text-[#8b949e] uppercase mt-1">Tables</p>
                            </div>
                            <div className="text-center bg-[#21262d] rounded p-2">
                                <LinkIcon className="w-4 h-4 mx-auto text-[#8b949e] mb-1" />
                                <span className="font-mono text-white text-sm">{Number(comp.link_count).toLocaleString()}</span>
                                <p className="text-[8px] text-[#8b949e] uppercase mt-1">Links</p>
                            </div>
                            <div className="text-center bg-[#21262d] rounded p-2">
                                <ShieldOff className={clsx("w-4 h-4 mx-auto mb-1", comp.url_mismatch ? "text-[#f85149]" : "text-[#8b949e]")} />
                                <span className={clsx("font-mono text-sm", comp.url_mismatch ? "text-[#f85149]" : "text-[#8b949e]")}>
                                    {comp.url_mismatch ? "Yes" : "No"}
                                </span>
                                <p className="text-[8px] text-[#8b949e] uppercase mt-1">Mismatch</p>
                            </div>
                        </div>

                        {/* Blind Spot Badges */}
                        <div className="mt-auto space-y-2">
                            {comp.name === 'careers360.com' && (
                                <>
                                    <div className="bg-[#4a1c1d] border border-[#742b2d] text-[#ff7b72] text-xs px-2 py-1 rounded w-full flex items-center gap-2">
                                        <ShieldAlert className="w-4 h-4 shrink-0" /> July Updates = 0 (3 years confirmed)
                                    </div>
                                    <div className="bg-[#1f6feb] bg-opacity-20 border border-[#1f6feb] text-[#79c0ff] text-xs px-2 py-1 rounded w-full flex items-center gap-2">
                                        <Activity className="w-4 h-4 shrink-0" /> Off-season build focused Nov/Dec
                                    </div>
                                </>
                            )}
                            {comp.name === 'shiksha.com' && (
                                <>
                                    <div className="bg-[#4a3a16] border border-[#7a5c20] text-[#e3b341] text-xs px-2 py-1 rounded w-full flex items-center gap-2">
                                        <ShieldAlert className="w-4 h-4 shrink-0" /> June Updates = 0
                                    </div>
                                    <div className="bg-[#4a3a16] border border-[#7a5c20] text-[#e3b341] text-xs px-2 py-1 rounded w-full flex items-center gap-2">
                                        <ShieldAlert className="w-4 h-4 shrink-0" /> April Silent Window Identified
                                    </div>
                                    <div className="bg-[#1a4a2b] border border-[#29743c] text-[#56d364] text-xs px-2 py-1 rounded w-full flex items-center gap-2">
                                        <Calendar className="w-4 h-4 shrink-0" /> Hyper-active July weekly cadence
                                    </div>
                                </>
                            )}
                            {comp.name === 'testbook.com' && (
                                <div className="bg-[#30363d] text-[#c9d1d9] text-xs px-2 py-1 rounded w-full flex items-center gap-2">
                                    Thin content — 0 tables, DA-reliant execution
                                </div>
                            )}
                            {/* FIX 4: Was checking 'collegedekho.com' but seed data uses 'collegedunia.com' */}
                            {(comp.name === 'collegedunia.com' || comp.name === 'sakshi.com') && (
                                <div className="bg-[#30363d] text-[#c9d1d9] text-xs px-2 py-1 rounded w-full flex items-center gap-2">
                                    Random updates — no coherent seasonal execution strategy mapped.
                                </div>
                            )}
                        </div>
                    </Card>
                ))}
            </div>

            {/* 2 & 3. Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-6">

                {/* Structural Comparison Bar Chart */}
                <Card className="h-[400px] flex flex-col">
                    <h2 className="text-lg font-semibold text-white mb-4">Structural Comparison</h2>
                    {isLoading ? (
                        <div className="w-full h-full flex items-center justify-center"><Skeleton className="w-[90%] h-[90%]" /></div>
                    ) : (
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
                                <XAxis dataKey="name" stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                <YAxis stroke="#8b949e" tick={{ fill: '#8b949e' }} />
                                <Tooltip
                                    cursor={{ fill: '#21262d' }}
                                    contentStyle={{ backgroundColor: '#161b22', borderColor: '#30363d', color: '#c9d1d9' }}
                                />
                                <Legend />
                                <Bar dataKey="Word Count" fill="#1f6feb" />
                                <Bar dataKey="Tables" fill="#3fb950" />
                                <Bar dataKey="Internal Links" fill="#d2a8ff" />
                            </BarChart>
                        </ResponsiveContainer>
                    )}
                </Card>

                {/* Update Pattern Timeline (Scatter/Dot Plot) */}
                <Card className="h-[400px] flex flex-col">
                    <h2 className="text-lg font-semibold text-white mb-4">Update Pattern Timeline</h2>
                    {timelineLoading ? (
                        <div className="w-full h-full flex items-center justify-center"><Skeleton className="w-[90%] h-[90%]" /></div>
                    ) : (
                        <ResponsiveContainer width="100%" height="100%">
                            <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
                                <XAxis
                                    type="category"
                                    dataKey="month"
                                    name="Month"
                                    allowDuplicatedCategory={false}
                                    stroke="#8b949e"
                                    tick={{ fill: '#8b949e' }}
                                />
                                <YAxis
                                    type="category"
                                    dataKey="competitor"
                                    name="Competitor"
                                    allowDuplicatedCategory={false}
                                    stroke="#8b949e"
                                    tick={{ fill: '#8b949e' }}
                                    width={90}
                                />
                                <ZAxis type="number" dataKey="z" range={[0, 400]} />
                                <Tooltip
                                    cursor={{ strokeDasharray: '3 3', stroke: '#8b949e' }}
                                    content={({ active, payload }) => {
                                        if (active && payload && payload.length) {
                                            const d = payload[0].payload;
                                            return (
                                                <div className="bg-[#161b22] border border-[#30363d] p-3 rounded text-sm text-[#c9d1d9] shadow-lg">
                                                    <p className="font-bold text-white mb-1">{d.competitor} — Month {d.month}/{d.year}</p>
                                                    {d.snapshot_count === 0 ? (
                                                        <p className="text-[#f85149] font-bold">ZERO Activity (Confirmed Gap)</p>
                                                    ) : (
                                                        <p>Snapshots: <span className="text-[#58a6ff] font-bold">{d.snapshot_count}</span></p>
                                                    )}
                                                    <p className="text-[10px] text-[#8b949e] uppercase mt-2 border-t border-[#30363d] pt-1">
                                                        Phase: {d.phase} <br /> Event: {d.event_type}
                                                    </p>
                                                </div>
                                            );
                                        }
                                        return null;
                                    }}
                                />
                                <Scatter
                                    name="Update Volume"
                                    data={timelineData || []}
                                    shape={<CustomShape />}
                                >
                                    {/* FIX 5: <cell> → <Cell> (React components must be PascalCase) */}
                                    {(timelineData || []).map((entry, index) => {
                                        let type = 'maintenance';
                                        if (entry.event_type === 'exam_peak_update' || entry.event_type === 'prep_refresh') type = 'major_update';
                                        if (entry.snapshot_count === 0) type = 'missing';
                                        return <Cell key={`cell-${index}`} fill={getEventColor(type)} />;
                                    })}
                                </Scatter>
                            </ScatterChart>
                        </ResponsiveContainer>
                    )}
                </Card>

            </div>

        </div>
    );
};

export default Competitors;