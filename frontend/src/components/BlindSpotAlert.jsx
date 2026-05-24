import React from 'react';
import clsx from 'clsx';
import { ShieldAlert, Info } from 'lucide-react';

const BlindSpotAlert = ({ type, month, confidence, days_advantage, className }) => {
    const isJuly = month === 7;
    const isJune = month === 6;
    const isApril = month === 4;

    let colorClass = "bg-[#21262d] border-[#30363d] text-[#c9d1d9]";
    if (isJuly) colorClass = "bg-[#4a1c1d] border-[#f85149] text-[#ff7b72]"; // Red
    else if (isJune || isApril) colorClass = "bg-[#4a3a16] border-[#e3b341] text-[#e3b341]"; // Gold

    return (
        <div className={clsx("border-l-4 p-3 rounded shadow-sm text-sm flex flex-col gap-2", colorClass, className)}>
            <div className="flex items-center gap-2 font-bold">
                {isJuly ? <ShieldAlert className="w-4 h-4" /> : <Info className="w-4 h-4" />}
                {type}
            </div>
            <div className="flex justify-between items-center opacity-90 text-xs mt-1 border-t border-current pt-2">
                <span>Conf: {Math.round((confidence || 0) * 100)}%</span>
                {days_advantage && <span>+{days_advantage} Days Adv.</span>}
            </div>
        </div>
    );
};

export default BlindSpotAlert;
