import React from 'react';
import { differenceInDays, format } from 'date-fns';
import clsx from 'clsx';
import { Clock } from 'lucide-react';

const DaysCountdown = ({ deadline, className }) => {
    if (!deadline) return null;
    const daysRemaining = differenceInDays(new Date(deadline), new Date());

    let colorClass = "text-[#3fb950] bg-[#1a4a2b] border-[#29743c]"; // > 30 Days (Green)
    if (daysRemaining < 0) {
        colorClass = "text-[#8b949e] bg-[#21262d] border-[#30363d]"; // Passed
    } else if (daysRemaining < 7) {
        colorClass = "text-[#f85149] bg-[#4a1c1d] border-[#742b2d]"; // < 7 Days (Red)
    } else if (daysRemaining <= 30) {
        colorClass = "text-[#e3b341] bg-[#4a3a16] border-[#7a5c20]"; // 7-30 Days (Orange)
    }

    return (
        <div className={clsx("inline-flex items-center gap-1.5 px-2 py-1 text-[11px] font-bold rounded border whitespace-nowrap", colorClass, className)} title={format(new Date(deadline), 'PP')}>
            <Clock className="w-3 h-3" />
            {daysRemaining >= 0 ? `${daysRemaining} days left` : 'Passed'}
        </div>
    );
};

export default DaysCountdown;
