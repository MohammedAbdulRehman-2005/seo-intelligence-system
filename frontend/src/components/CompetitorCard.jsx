import React from 'react';
import clsx from 'clsx';
import { Activity, ShieldAlert, FileText, Database, Link as LinkIcon, ShieldOff, Calendar } from 'lucide-react';

const CompetitorCard = ({ comp }) => {
    return (
        <div className="flex flex-col bg-[#161b22] border border-[#30363d] rounded-lg shadow-sm p-4 h-full">
            <div className="flex justify-between items-start border-b border-[#30363d] pb-3 mb-3">
                <div>
                    <h3 className="text-xl font-bold text-white">{comp.display_name || comp.name}</h3>
                    <span className="text-xs text-[#8b949e] uppercase tracking-wide">
                        {comp.strategy_type?.replace(/_/g, ' ') || 'Unknown Strategy'}
                    </span>
                </div>
                <div className="text-right">
                    <span className={clsx(
                        "px-3 py-1 rounded text-xs font-bold uppercase",
                        (comp.predictability_score || 0) > 0.8 ? "text-[#3fb950] bg-[#1a4a2b]" : "text-[#f85149] bg-[#4a1c1d]"
                    )}>
                        {(comp.predictability_score || 0) > 0.8 ? "Highly Predictable" : "Unpredictable"}
                    </span>
                    <p className="text-[10px] text-[#8b949e] mt-1">Score: {comp.predictability_score?.toFixed(2) || '0.00'}</p>
                </div>
            </div>

            <div className="grid grid-cols-4 gap-2 mb-4">
                <div className="text-center bg-[#21262d] rounded p-2">
                    <FileText className="w-4 h-4 mx-auto text-[#8b949e] mb-1" />
                    <span className="font-mono text-white text-sm">{comp.word_count || 0}</span>
                </div>
                <div className="text-center bg-[#21262d] rounded p-2">
                    <Database className="w-4 h-4 mx-auto text-[#8b949e] mb-1" />
                    <span className="font-mono text-white text-sm">{comp.table_count || 0}</span>
                </div>
                <div className="text-center bg-[#21262d] rounded p-2">
                    <LinkIcon className="w-4 h-4 mx-auto text-[#8b949e] mb-1" />
                    <span className="font-mono text-white text-sm">{comp.link_count || 0}</span>
                </div>
                <div className="text-center bg-[#21262d] rounded p-2">
                    <ShieldOff className="w-4 h-4 mx-auto text-[#f85149] mb-1" />
                    <span className="font-mono text-[#f85149] text-sm">Yes</span>
                    <p className="text-[8px] text-[#8b949e] uppercase mt-1">Mismatch</p>
                </div>
            </div>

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
                {(comp.name === 'collegedekho.com' || comp.name === 'adda247.com') && (
                    <div className="bg-[#30363d] text-[#c9d1d9] text-xs px-2 py-1 rounded w-full flex items-center gap-2">
                        Random updates — no coherent seasonal execution strategy mapped.
                    </div>
                )}
            </div>
        </div>
    );
};

export default CompetitorCard;
