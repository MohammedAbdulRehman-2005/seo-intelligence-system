import axios from 'axios';

const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
    headers: {
        'Content-Type': 'application/json',
    },
});

// Optionally add interceptors if X-API-Key is handled via localStorage or env later.
// api.interceptors.request.use(config => {
//   config.headers['X-API-Key'] = '...';
//   return config;
// });

export const fetchDashboard = async () => {
    const { data } = await api.get('/predictions/dashboard');
    return data;
};

export const fetchCompetitors = async () => {
    const { data } = await api.get('/competitors/');
    return data;
};

export const fetchCompetitorPredictions = async (name) => {
    const { data } = await api.get(`/competitors/${encodeURIComponent(name)}/predictions`);
    return data;
};

export const fetchKeywords = async () => {
    const { data } = await api.get('/keywords/');
    return data;
};

export const fetchUncontestedKeywords = async () => {
    const { data } = await api.get('/keywords/uncontested');
    return data;
};

export const fetchSeasonality = async () => {
    const { data } = await api.get('/trends/seasonality');
    return data;
};

export const fetchCurrentTrend = async () => {
    const { data } = await api.get('/trends/current');
    return data;
};

export const fetchCalendarGantt = async () => {
    const { data } = await api.get('/calendar/gantt-data');
    return data;
};

export const fetchRevenueForecast = async (year) => {
    const { data } = await api.get(`/revenue/forecast`, { params: { year } });
    return data;
};

export const predictUpdateProbability = async (body) => {
    const { data } = await api.post('/predictions/update-probability', body);
    return data;
};

export const fetchMLStatus = async () => {
    const { data } = await api.get('/ml/status');
    return data;
};

export const generateAiRecommendation = async (data) => {
    const response = await api.post('/ai/ai-recommendation', data);
    return response.data;
};
export const fetchAiHistory = async () => {
    const response = await api.get('/ai/history');
    return response.data;
};

export default api;
