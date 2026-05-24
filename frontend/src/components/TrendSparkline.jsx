import React from 'react';
import { LineChart, Line, ResponsiveContainer } from 'recharts';

const TrendSparkline = ({ data, color = "#58a6ff" }) => {
    if (!data || data.length === 0) return null;
    return (
        <div className="w-[100px] h-[40px]">
            <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data}>
                    <Line
                        type="monotone"
                        dataKey="value" // Expects data like [{value: 10}, {value: 20}]
                        stroke={color}
                        strokeWidth={2}
                        dot={false}
                        isAnimationActive={false}
                    />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
};

export default TrendSparkline;
