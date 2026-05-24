import React from 'react';
import clsx from 'clsx';

const ProbabilityGauge = ({ probability = 0, className }) => {
    const probPercent = Math.round(probability * 100);
    const radius = 45;
    const circumference = Math.PI * radius;
    const strokeDashoffset = circumference - (probPercent / 100) * circumference;

    let color = '#3fb950'; // Green
    if (probPercent > 70) color = '#f85149'; // Red
    else if (probPercent > 40) color = '#e3b341'; // Yellow

    return (
        <div className={clsx("flex flex-col items-center justify-center relative w-[180px] h-[90px] overflow-hidden mx-auto", className)}>
            <svg viewBox="0 0 100 50" className="w-[180px]">
                <path d="M 5 50 A 45 45 0 0 1 95 50" fill="none" stroke="#161b22" strokeWidth="10" strokeLinecap="round" />
                <path
                    d="M 5 50 A 45 45 0 0 1 95 50"
                    fill="none"
                    stroke={color}
                    strokeWidth="10"
                    strokeLinecap="round"
                    strokeDasharray={circumference}
                    strokeDashoffset={strokeDashoffset}
                    className="transition-all duration-1000 ease-out"
                />
            </svg>
            <div className="absolute bottom-0 text-center flex flex-col items-center">
                <span className="text-3xl font-black text-white">{probPercent}%</span>
            </div>
        </div>
    );
};

export default ProbabilityGauge;
