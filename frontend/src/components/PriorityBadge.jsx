import React from 'react';
import clsx from 'clsx';

const PriorityBadge = ({ tier, className }) => {
    const getStyles = (tier) => {
        switch (tier?.toUpperCase()) {
            case 'CRITICAL':
                return 'bg-[#f85149] text-white';
            case 'HIGH':
                return 'bg-[#e3b341] text-black';
            case 'MEDIUM':
                return 'bg-[#d2a8ff] text-black'; // Using purple/yellow alternative for medium based on theme
            case 'LOW':
            default:
                return 'bg-[#30363d] text-white';
        }
    };

    return (
        <span className={clsx("px-2 py-1 text-[10px] font-bold uppercase rounded", getStyles(tier), className)}>
            {tier || 'UNKNOWN'}
        </span>
    );
};

export default PriorityBadge;
